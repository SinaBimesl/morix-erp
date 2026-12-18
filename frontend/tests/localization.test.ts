import { describe, it, expect } from 'vitest';
import { exactNumber, money, dateInput, utcFromPersian, asciiDigits } from '@/lib/i18n';
import { validator } from '@/features/validation';
import { operation, nonnull } from '@/api/runtime';
describe('exact localization', () => {
  it('retains decimal precision beyond Number safe integer range', () => {
    expect(exactNumber('99999999999999.9999')).toBe('۹۹٬۹۹۹٬۹۹۹٬۹۹۹٬۹۹۹٫۹۹۹۹');
    expect(money('10.0001', 'IRT')).toBe('۱۰٫۰۰۰۱ تومان ایران (IRT)');
    expect(money('10', 'USD')).toContain('USD');
  });
  it('normalizes Persian and Arabic input digits', () =>
    expect(asciiDigits('۱۲۳٬۴۵۶٫۷٨')).toBe('123456.78'));
  it('round trips a Persian date to a timezone-aware UTC instant', () => {
    const instant = '2026-03-21T11:00:00.000Z';
    expect(dateInput(instant)).toBe('1405/01/01 14:30');
    expect(utcFromPersian('۱۴۰۵/۰۱/۰۱ ۱۴:۳۰')).toBe(instant);
  });
  it('rejects invalid Persian calendar dates and clock values', () => {
    for (const input of ['1405/13/01 12:00', '1405/12/30 12:00', '1405/01/01 25:00', '2026-01-01'])
      expect(() => utcFromPersian(input)).toThrow();
  });
  it('uses the string branch of actual financial and stock decimal contracts', () => {
    const source = operation('post', '/api/v1/inventory/items/{item_id}/movements').body!;
    const field = nonnull(source).properties!.delta;
    const parsed = validator(field).parse('۱۲۳۴۵۶۷۸۹۰۱۲٫۱۲۳');
    expect(parsed).toBe('123456789012.123');
    expect(typeof parsed).toBe('string');
  });
  it('rejects unknown fields while allowing an explicit nullable clear', () => {
    expect(
      validator({
        type: 'object',
        properties: { notes: { anyOf: [{ type: 'string' }, { type: 'null' }] } },
      }).parse({ notes: null }),
    ).toEqual({ notes: null });
    expect(() =>
      validator({ type: 'object', properties: {} }).parse({ is_superuser: true }),
    ).toThrow();
  });
});

it('omits empty optional filter fields when the schema has no required list', () => {
  expect(
    validator({
      type: 'object',
      properties: { q: { type: 'string' }, include_inactive: { type: 'boolean' } },
    }).parse({ q: 'مشتری' }),
  ).toEqual({ q: 'مشتری' });
});

it('keeps literal boolean lifecycle actions as booleans', () => {
  expect(
    validator({
      type: 'object',
      properties: { is_active: { type: 'boolean', const: false } },
      required: ['is_active'],
    }).parse({ is_active: false }),
  ).toEqual({ is_active: false });
});
