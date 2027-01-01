import assert from 'node:assert/strict';
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import test from 'node:test';
import {
  classifyRemainingQuota,
  classifyResetCountdown,
  classifyUsage,
  formatResetCountdown,
  inferCapacity,
  isValidConversationId,
  parseAgyUsageJson,
  parseTranscriptText,
  readPluginUiLanguage,
  readTailTextBounded,
  resolveUiLanguage,
} from './meter_core.mjs';

test('classifyUsage enforces 4-level green/yellow/orange/red scale', () => {
  assert.equal(classifyUsage(449_999, 1_000_000).level, 'green');
  assert.equal(classifyUsage(450_000, 1_000_000).level, 'yellow');
  assert.equal(classifyUsage(450_000, 1_000_000).approachingOrange, true);
  assert.equal(classifyUsage(450_000, 2_000_000).level, 'yellow');
  assert.equal(classifyUsage(90_000, 200_000).level, 'yellow');
  assert.equal(classifyUsage(600_000, 1_000_000).level, 'orange');
  assert.equal(classifyUsage(799_999, 1_000_000).level, 'orange');
  assert.equal(classifyUsage(800_000, 1_000_000).level, 'red');
});

test('inferCapacity detects model capacities and overrides', () => {
  assert.equal(inferCapacity('gemini-4-neon-high'), 1_000_000);
  assert.equal(inferCapacity('claude-sonnet-5-5-medium'), 200_000);
  assert.equal(inferCapacity('auto', 500_000), 500_000);
});

test('isValidConversationId accepts valid ids and rejects dot or traversal', () => {
  assert.equal(isValidConversationId('46a3ec09-25ac-4adb-acb7-a256d435f20b'), true);
  assert.equal(isValidConversationId('conv_01.ok'), true);
  assert.equal(isValidConversationId('.'), false);
  assert.equal(isValidConversationId('..'), false);
  assert.equal(isValidConversationId('a..b'), false);
  assert.equal(isValidConversationId('../secret'), false);
  assert.equal(isValidConversationId(''), false);
  assert.equal(isValidConversationId('dir/file'), false);
});

test('parseTranscriptText computes input + cache_read tokens and history', () => {
  const sample = [
    'bad-line',
    JSON.stringify({ step_index: 1, type: 'PLANNER_RESPONSE', model: 'gemini-4-neon-high', input_tokens: 20_000, cache_read_tokens: 0, output_tokens: 500 }),
    JSON.stringify({ step_index: 5, type: 'PLANNER_RESPONSE', model: 'gemini-4-neon-high', input_tokens: 4_000, cache_read_tokens: 616_000, output_tokens: 700 }),
  ].join('\n');
  const parsed = parseTranscriptText(sample);
  assert.equal(parsed.available, true);
  assert.equal(parsed.usedTokens, 620_000);
  assert.equal(parsed.percent, 62.0);
  assert.equal(parsed.level, 'orange');
  assert.equal(parsed.turnsRecorded, 2);
  assert.equal(parsed.history.length, 2);
});

test('parseAgyUsageJson extracts Gemini and Claude/GPT quota pools and countdowns', () => {
  const now = Date.parse('2026-12-23T14:00:00Z');
  const sample = JSON.stringify({
    command: {
      name: 'usage',
      data: {
        groups: [
          {
            name: 'Gemini Models',
            buckets: [
              { id: 'gemini-weekly', window: 'weekly', remaining_fraction: 0.923, reset_time: '2026-12-30T06:00:00Z' },
              { id: 'gemini-5h', window: '5h', remaining_fraction: 0.18, reset_time: '2026-12-23T15:30:00Z' },
            ],
          },
          {
            name: 'Claude and GPT models',
            buckets: [
              { id: '3p-weekly', window: 'weekly', remaining_fraction: 1 },
              { id: '3p-5h', window: '5h', remaining_fraction: 0.08 },
            ],
          },
        ],
      },
    },
  });
  const parsed = parseAgyUsageJson(sample, now);
  assert.equal(parsed.available, true);
  assert.equal(parsed.groups.length, 2);
  assert.equal(parsed.groups[0].shortName, 'Gemini');
  assert.equal(parsed.groups[0].buckets[0].remainingPct, 92);
  assert.equal(parsed.groups[0].buckets[0].level, 'green');
  assert.equal(parsed.groups[0].buckets[0].resetIn, '6d 16h');
  assert.equal(parsed.groups[0].buckets[0].resetLevel, 'red');
  assert.equal(parsed.groups[0].buckets[1].remainingPct, 18);
  assert.equal(parsed.groups[0].buckets[1].level, 'orange');
  assert.equal(parsed.groups[0].buckets[1].resetIn, '1h 30m');
  assert.equal(parsed.groups[0].buckets[1].resetLevel, 'orange');
  assert.equal(parsed.groups[1].buckets[0].resetLevel, 'green');
  assert.equal(parsed.groups[1].buckets[1].level, 'red');
  assert.equal(parsed.groups[1].buckets[1].resetLevel, 'green');
  assert.equal(classifyRemainingQuota(35), 'yellow');
  assert.equal(formatResetCountdown('2026-12-23T14:45:00Z', now), '45m');
});

test('classifyResetCountdown colors wait time independently of quota (<25% green, 25-50% orange, >50% red)', () => {
  const now = Date.parse('2026-12-23T14:00:00Z');
  assert.equal(classifyResetCountdown('', '5h', now).level, 'green');
  assert.equal(classifyResetCountdown('2026-12-23T14:48:00Z', '5h', now).level, 'green');
  assert.equal(classifyResetCountdown('2026-12-23T15:47:00Z', '5h', now).level, 'orange');
  assert.equal(classifyResetCountdown('2026-12-23T17:10:00Z', '5h', now).level, 'red');
  assert.equal(classifyResetCountdown('2026-12-24T04:00:00Z', 'weekly', now).level, 'green');
  assert.equal(classifyResetCountdown('2026-12-25T18:00:00Z', 'weekly', now).level, 'orange');
  assert.equal(classifyResetCountdown('2026-12-28T08:00:00Z', 'weekly', now).level, 'red');
});

test('parseTranscriptText produces 5-category breakdown summing to usedTokens and resets on CHECKPOINT', () => {
  const lines = [
    JSON.stringify({ step_index: 0, type: 'USER_INPUT', content: 'Hello '.repeat(50) }),
    JSON.stringify({ step_index: 1, type: 'SYSTEM_MESSAGE', content: 'SessionStart hook notice' }),
    JSON.stringify({
      step_index: 2,
      type: 'PLANNER_RESPONSE',
      model: 'gemini-4-neon-high',
      input_tokens: 24_000,
      cache_read_tokens: 0,
      output_tokens: 400,
      thinking: 'Plan '.repeat(200),
      content: 'Checking files '.repeat(80),
      tool_calls: [
        { name: 'read_file', args: { Path: 'a.js' } },
        { name: 'invoke_subagent', args: { TypeName: 'research', Prompt: 'Check docs' } },
      ],
    }),
    JSON.stringify({ step_index: 3, type: 'GENERIC', content: 'file content '.repeat(400) }),
    JSON.stringify({ step_index: 4, type: 'GENERIC', content: 'subagent launched '.repeat(120) }),
    JSON.stringify({ step_index: 5, type: 'SYSTEM_MESSAGE', content: '[Message] timestamp=2026-12-31T00:00:00Z sender=sub-123 result=' + 'x'.repeat(800) }),
    JSON.stringify({ step_index: 6, type: 'PLANNER_RESPONSE', model: 'gemini-4-neon-high', input_tokens: 2_000, cache_read_tokens: 38_000, output_tokens: 200, content: 'Done!' }),
  ].join('\n');
  const parsed = parseTranscriptText(lines);
  assert.equal(parsed.available, true);
  assert.equal(parsed.usedTokens, 40_000);
  const b = parsed.breakdown;
  assert.equal(b.conversation + b.tools + b.subagents + b.thinking + b.system, 40_000);
  assert.ok(b.conversation > 0);
  assert.ok(b.tools > 0);
  assert.ok(b.subagents > 0);
  assert.ok(b.thinking > 0);
  assert.ok(b.system > 0);

  const afterCompaction = [
    lines,
    JSON.stringify({ step_index: 7, type: 'CHECKPOINT', content: '# Resuming from a compaction\nSummary...' }),
    JSON.stringify({ step_index: 8, type: 'PLANNER_RESPONSE', model: 'gemini-4-neon-high', input_tokens: 22_000, cache_read_tokens: 0, output_tokens: 100, content: 'Resumed' }),
  ].join('\n');
  const compacted = parseTranscriptText(afterCompaction);
  assert.equal(compacted.usedTokens, 22_000);
  assert.equal(compacted.breakdown.tools, 0);
  assert.equal(compacted.breakdown.subagents, 0);
  assert.equal(compacted.breakdown.conversation + compacted.breakdown.tools + compacted.breakdown.subagents + compacted.breakdown.thinking + compacted.breakdown.system, 22_000);
});

test('resolveUiLanguage and readPluginUiLanguage select Thai only for Thai and English otherwise', () => {
  assert.equal(resolveUiLanguage('Thai'), 'th');
  assert.equal(resolveUiLanguage('ภาษาไทย'), 'th');
  assert.equal(resolveUiLanguage('th'), 'th');
  assert.equal(resolveUiLanguage('TH-th'), 'th');
  assert.equal(resolveUiLanguage('English'), 'en');
  assert.equal(resolveUiLanguage('Japanese'), 'en');
  assert.equal(resolveUiLanguage(''), 'en');
  assert.equal(resolveUiLanguage('{{CHAT_AND_ARTIFACTS_LANGUAGE}}'), 'en');

  const usage = classifyUsage(460_000, 1_000_000);
  assert.equal(usage.labelEn, 'Warning');
  assert.equal(usage.labelTh, 'เตือน');
  assert.ok(usage.adviceEn.includes('450K/45%'));

  const dir = mkdtempSync(join(tmpdir(), 'cm-lang-'));
  try {
    assert.equal(readPluginUiLanguage(dir), 'en');
    writeFileSync(join(dir, 'ui_config.json'), JSON.stringify({ language: 'Thai' }), 'utf-8');
    assert.equal(readPluginUiLanguage(dir), 'th');
    writeFileSync(join(dir, 'ui_config.json'), JSON.stringify({ language: 'Japanese' }), 'utf-8');
    assert.equal(readPluginUiLanguage(dir), 'en');
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test('readTailTextBounded reads only bounded tail bytes of large transcripts', () => {
  const dir = mkdtempSync(join(tmpdir(), 'cm-tail-'));
  try {
    const file = join(dir, 'transcript.jsonl');
    const filler = JSON.stringify({ step_index: 1, type: 'GENERIC', content: 'x'.repeat(2048) });
    const latest = JSON.stringify({ step_index: 99, type: 'PLANNER_RESPONSE', model: 'gemini-4-neon-high', input_tokens: 5000, cache_read_tokens: 455000, output_tokens: 200 });
    const big = `${Array(200).fill(filler).join('\n')}\n${latest}\n`;
    writeFileSync(file, big, 'utf-8');
    const tail = readTailTextBounded(file, Buffer.byteLength(big, 'utf-8'), 65536);
    assert.equal(tail.truncatedHead, true);
    const parsed = parseTranscriptText(tail.text);
    assert.equal(parsed.available, true);
    assert.equal(parsed.usedTokens, 460000);
    assert.equal(parsed.level, 'yellow');
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test('inferCapacity supports context_capacity.json and CONTEXT_METER_CAPACITY_MAP', () => {
  const dir = mkdtempSync(join(tmpdir(), 'cm-cap-'));
  const prevMap = process.env.CONTEXT_METER_CAPACITY_MAP;
  try {
    const ckDir = join(dir, '.agents', 'ck');
    mkdirSync(ckDir, { recursive: true });
    writeFileSync(join(ckDir, 'context_capacity.json'), JSON.stringify({ 'claude-opus-5': 1_000_000 }), 'utf-8');
    delete process.env.CONTEXT_METER_CAPACITY_MAP;
    assert.equal(inferCapacity('claude-opus-5-high', null, { repoRoot: dir }), 1_000_000);

    process.env.CONTEXT_METER_CAPACITY_MAP = JSON.stringify({ 'claude-opus-5-high': 2_000_000 });
    assert.equal(inferCapacity('claude-opus-5-high', null, { repoRoot: dir }), 2_000_000);
  } finally {
    if (prevMap === undefined) delete process.env.CONTEXT_METER_CAPACITY_MAP;
    else process.env.CONTEXT_METER_CAPACITY_MAP = prevMap;
    rmSync(dir, { recursive: true, force: true });
  }
});

test('parseTranscriptText ignores input_tokens on non-PLANNER_RESPONSE records', () => {
  const lines = [
    JSON.stringify({ step_index: 1, type: 'PLANNER_RESPONSE', model: 'gemini-4-neon-high', input_tokens: 10000, cache_read_tokens: 20000, output_tokens: 100 }),
    JSON.stringify({ step_index: 2, type: 'GENERIC', model: 'gemini-4-neon-high', input_tokens: 999999, cache_read_tokens: 0, output_tokens: 0 }),
  ].join('\n');
  const parsed = parseTranscriptText(lines);
  assert.equal(parsed.available, true);
  assert.equal(parsed.usedTokens, 30000);
  assert.equal(parsed.turnsRecorded, 1);
});
