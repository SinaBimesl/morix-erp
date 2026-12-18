import { describe, it, expect } from 'vitest';
import { contract, operation, nonnull } from '@/api/runtime';
import {
  modules,
  moduleByKey,
  apiPath,
  listOperation,
  detailOperation,
  childOperations,
} from '@/features/modules';
import { withTransitions } from '@/features/workspace';
import { ApiError } from '@/api/client';
import { operations } from '@/api/operations';
describe('V1 contract coverage', () => {
  it('has a typed wrapper for every reviewed OpenAPI operation', () => {
    expect(Object.keys(operations).sort()).toEqual(Object.keys(contract.operations).sort());
    expect(Object.keys(operations).length).toBeGreaterThanOrEqual(137);
  });
  it('covers module root, detail and workflow routes without inventing endpoints', () => {
    const covered = new Set([
      'GET /health',
      'GET /api/v1/users/directory',
      'GET /health/db',
      'GET /api/v1/reports/workload',
      'GET /api/v1/finance/records/conversion',
    ]);
    for (const m of modules) {
      const list = listOperation(m);
      expect(list).toBeDefined();
      covered.add('GET ' + apiPath(m));
      const create = operation('post', apiPath(m));
      if (create) covered.add('POST ' + create.path);
      const detail = detailOperation(m);
      if (detail) {
        for (const method of ['GET', 'PATCH', 'DELETE'])
          if (operation(method, detail.path)) covered.add(method + ' ' + detail.path);
        for (const child of childOperations(m))
          covered.add(child.method.toUpperCase() + ' ' + child.path);
      }
    }
    for (const key of Object.keys(operations).filter((key) => key.includes('/auth/')))
      covered.add(key);
    expect(Object.keys(operations).filter((key) => !covered.has(key))).toEqual([]);
  });
  it('requires a module permission on every non-auth business operation', () => {
    for (const op of Object.values(contract.operations).filter(
      (o) =>
        o.path.startsWith('/api/v1/') &&
        !o.path.includes('/auth/') &&
        !o.path.endsWith('/users/directory'),
    ))
      expect(op.permission).toMatch(/^[a-z_]+\.[a-z_]+$/);
  });
  it('limits repair options to the current stage and valid successors', () => {
    const op = withTransitions(
      operation('patch', '/api/v1/repair-orders/{order_id}'),
      moduleByKey('repairs')!,
      {
        status: 'quality_control',
      },
    );
    expect(nonnull(op.body!).properties?.status.enum).toEqual([
      'quality_control',
      'in_progress',
      'ready_for_handover',
      'cancelled',
    ]);
  });
  it('keeps internal failures out of support messages', () => {
    const err = new ApiError(500, 'request-1', { detail: 'secret database credentials' });
    expect(err.message).not.toContain('secret');
    expect(err.requestId).toBe('request-1');
  });
});
