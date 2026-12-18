import source from './contract.json' with { type: 'json' };
import { operations } from './operations';
export type Row = Record<string, unknown>;
export type Schema = {
  $ref?: string;
  type?: string;
  format?: string;
  properties?: Record<string, Schema>;
  required?: string[];
  items?: Schema;
  anyOf?: Schema[];
  oneOf?: Schema[];
  enum?: string[];
  const?: string | number | boolean;
  default?: unknown;
  minLength?: number;
  maxLength?: number;
  minItems?: number;
  maxItems?: number;
  minimum?: number;
  maximum?: number;
  exclusiveMinimum?: number;
  pattern?: string;
};
export type Operation = {
  path: string;
  method: string;
  permission: string | null;
  body: Schema | null;
  parameters: { name: string; in: string; required?: boolean; schema: Schema }[];
};
export const contract = source as unknown as {
  operations: Record<string, Operation>;
  schemas: Record<string, Schema>;
};
export function schema(value: Schema): Schema {
  return value.$ref ? schema(contract.schemas[value.$ref.split('/').pop()!]) : value;
}
export function nonnull(value: Schema): Schema {
  const s = schema(value);
  return s.anyOf
    ? nonnull((s.anyOf.find((s) => s.type === 'string') ?? s.anyOf.find((s) => s.type !== 'null'))!)
    : s;
}
export const operation = (method: string, path: string) =>
  contract.operations[method.toUpperCase() + ' ' + path];
// Only dynamic boundary. Callers use metadata from the reviewed contract and a
// schema-validated body; every generated wrapper remains checked against paths.
type RuntimeOperation = (input: {
  params: { path: Record<string, string>; query?: Record<string, unknown> };
  body?: unknown;
  signal?: AbortSignal;
}) => Promise<{ data?: unknown }>;
export async function execute(
  op: Operation,
  path: Record<string, string> = {},
  body?: unknown,
  query?: Record<string, unknown>,
  signal?: AbortSignal,
): Promise<unknown> {
  const handler = operations[
    (op.method.toUpperCase() + ' ' + op.path) as keyof typeof operations
  ] as unknown as RuntimeOperation;
  if (!handler) throw new Error('Unsupported contract operation');
  const result = await handler({
    params: { path, query },
    ...(body === undefined ? {} : { body }),
    signal,
  });
  return result.data;
}
export function rows(data: unknown): Row[] {
  if (Array.isArray(data)) return data as Row[];
  if (data && typeof data === 'object' && 'items' in data && Array.isArray(data.items))
    return data.items as Row[];
  return [];
}
export function total(data: unknown): number {
  return data && typeof data === 'object' && 'total' in data
    ? Number(data.total)
    : rows(data).length;
}
