import assert from 'node:assert/strict';
import { mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import test from 'node:test';
import {
  classifyRemainingQuota,
  classifyUsage,
  formatResetCountdown,
  inferCapacity,
  isValidConversationId,
  parseAgyUsageJson,
  parseTranscriptText,
  readTailTextBounded,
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
  assert.equal(parsed.groups[0].buckets[1].remainingPct, 18);
  assert.equal(parsed.groups[0].buckets[1].level, 'orange');
  assert.equal(parsed.groups[0].buckets[1].resetIn, '1h 30m');
  assert.equal(parsed.groups[1].buckets[1].level, 'red');
  assert.equal(classifyRemainingQuota(35), 'yellow');
  assert.equal(formatResetCountdown('2026-12-23T14:45:00Z', now), '45m');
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
