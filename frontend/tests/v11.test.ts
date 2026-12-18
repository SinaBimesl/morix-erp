import { it, expect } from 'vitest';
import { moveBlock, type Block } from '@/features/invoice-builder';
import { removalAction } from '@/features/lifecycle';
import { moduleByKey } from '@/features/modules';
import { nonnull } from '@/api/runtime';

it('reorders invoice blocks without dropping their authoritative binding or custom text', () => {
  const blocks: Block[] = [
    { id: 'a', kind: 'totals', label: 'جمع', text: '' },
    { id: 'b', kind: 'text', label: '', text: 'User text' },
  ];
  const result = moveBlock(blocks, 1, 0);
  expect(result.map((b) => b.id)).toEqual(['b', 'a']);
  expect(result[1].kind).toBe('totals');
  expect(result[0].text).toBe('User text');
  expect(blocks.map((b) => b.id)).toEqual(['a', 'b']);
  expect(moveBlock(blocks, 0, -1)).toBe(blocks);
});
it('offers safe actions for open work and preserves paid and terminal documents', () => {
  const repairs = moduleByKey('repairs')!;
  expect(removalAction(repairs, { status: 'received' })?.title).toBe('لغو سفارش');
  expect(removalAction(repairs, { status: 'handed_over' })).toBeUndefined();
  const finance = moduleByKey('finance')!;
  expect(removalAction(finance, { status: 'open', paid_amount: '1.0000' })).toBeUndefined();
  expect(removalAction(finance, { status: 'open', paid_amount: '0.0000' })?.title).toBe(
    'ابطال سند',
  );
  const item = removalAction(moduleByKey('inventory')!, { is_active: true });
  expect(nonnull(item!.op.body!).properties?.is_active.const).toBe(false);
});
