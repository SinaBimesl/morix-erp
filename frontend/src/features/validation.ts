import { z } from 'zod';
import { nonnull, schema, type Schema } from '@/api/runtime';
import { asciiDigits, utcFromPersian } from '@/lib/i18n';
import fa from 'zod/v4/locales/fa.js';
z.config(fa());
export function validator(source: Schema, required = true): z.ZodType {
  const s = schema(source);
  const n = nonnull(s);
  let v: z.ZodType;
  if (n.const !== undefined) v = z.literal(n.const);
  else if (n.enum) v = z.enum(n.enum as [string, ...string[]]);
  else if (n.type === 'object')
    v = z
      .object(
        Object.fromEntries(
          Object.entries(n.properties ?? {}).map(([k, p]) => [
            k,
            validator(p, n.required?.includes(k) ?? false),
          ]),
        ),
      )
      .strict();
  else if (n.type === 'array') {
    let a = z.array(validator(n.items!));
    if (n.minItems !== undefined) a = a.min(n.minItems, 'حداقل یک ردیف لازم است.');
    if (n.maxItems !== undefined) a = a.max(n.maxItems);
    v = a;
  } else if (n.type === 'boolean') v = z.boolean();
  else if (n.type === 'integer' || n.type === 'number') {
    let number = z.number();
    if (n.type === 'integer') number = number.int('عدد صحیح وارد کنید.');
    if (n.minimum !== undefined) number = number.min(n.minimum);
    if (n.maximum !== undefined) number = number.max(n.maximum);
    if (n.exclusiveMinimum !== undefined) number = number.gt(n.exclusiveMinimum);
    v = z.preprocess(
      (value) => (typeof value === 'string' ? Number(asciiDigits(value)) : value),
      number,
    );
  } else if (n.format === 'date-time')
    v = z.string().transform((value, ctx) => {
      try {
        return utcFromPersian(value);
      } catch (e) {
        ctx.addIssue({ code: 'custom', message: (e as Error).message });
        return z.NEVER;
      }
    });
  else {
    let text = z.string();
    if (n.minLength !== undefined) text = text.min(n.minLength, 'این مقدار الزامی است.');
    if (n.maxLength !== undefined) text = text.max(n.maxLength, 'متن بیش از حد طولانی است.');
    if (n.format === 'uuid') text = text.uuid('موردی از فهرست انتخاب کنید.');
    if (n.format === 'email') text = text.email('ایمیل معتبر وارد کنید.');
    if (n.pattern) text = text.regex(new RegExp(n.pattern), 'قالب مقدار معتبر نیست.');
    v = text;
    // Pydantic exact Decimal input accepts number OR patterned string. Select the
    // string branch so financial amounts never pass through JavaScript Number.
    if (s.anyOf?.some((b) => b.type === 'number'))
      v = z.preprocess((value) => (typeof value === 'string' ? asciiDigits(value) : value), text);
  }
  if (s.anyOf?.some((b) => b.type === 'null') || s.type === 'null') v = v.nullable();
  if (!required)
    v = z.preprocess(
      (value) => (value === '' || value === undefined ? undefined : value),
      v.optional(),
    );
  return v;
}
