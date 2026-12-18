import Decimal from 'decimal.js';
import {
  CalendarDateTime,
  GregorianCalendar,
  PersianCalendar,
  toCalendar,
  toZoned,
  fromDate,
} from '@internationalized/date';

export const labels: Record<string, string> = {
  staff_id: 'کارمند انجام دهنده',
  stock_item_id: 'کالای مصرفی انبار',
  title: 'عنوان',
  assignee_ids: 'مسئولان',
  assignee_id: 'مسئول',
  created_by_id: 'ایجاد کننده',
  deadline: 'مهلت انجام',
  priority: 'اولویت',
  linked_module: 'بخش مرتبط',
  linked_record_id: 'پرونده مرتبط',
  title_fa: 'عنوان مجوز',
  description_fa: 'شرح مجوز',
  module_title_fa: 'بخش',
  module: 'بخش',
  due_by: 'موعد تا تاریخ',
  include_archived: 'نمایش بایگانی شده‌ها',
  include_inactive: 'نمایش غیرفعال‌ها',
  q: 'جستجو در همه موارد',
  role_id: 'نقش',
  contact_channel_id: 'راه آشنایی',
  id: 'شناسه',
  name: 'نام',
  name_fa: 'نام فارسی',
  code: 'کد',
  description: 'شرح',
  display_name: 'نام مشتری',
  phone: 'تلفن',
  email: 'ایمیل',
  notes: 'یادداشت',
  note: 'یادداشت',
  is_active: 'فعال',
  is_archived: 'بایگانی شده',
  is_cancelled: 'لغو شده',
  sort_order: 'ترتیب نمایش',
  parent_id: 'زیرمجموعه',
  customer_id: 'مشتری',
  item_type_id: 'نوع ساز',
  item_description: 'مشخصات ساز',
  reported_issue: 'ایراد اعلام شده',
  service_ids: 'خدمات تعمیر',
  status: 'وضعیت',
  previous_status: 'وضعیت قبلی',
  transition_note: 'شرح تشخیص یا تغییر مرحله',
  created_at: 'زمان ایجاد',
  updated_at: 'آخرین تغییر',
  recorded_at: 'زمان ثبت',
  occurred_at: 'زمان رویداد',
  actor_id: 'کاربر انجام دهنده',
  equipment_type_id: 'نوع تجهیز',
  equipment_id: 'تجهیز',
  task_id: 'کار نگهداری',
  interval_days: 'دوره (روز)',
  next_due_at: 'موعد بعدی',
  performed_at: 'زمان انجام',
  last_performed_at: 'آخرین سرویس',
  recorded_by_id: 'ثبت کننده',
  quantity: 'مقدار',
  completed_quantity: 'مقدار تکمیل شده',
  product_id: 'محصول',
  supply_id: 'مواد مصرفی',
  unit: 'واحد',
  balance: 'مانده',
  balance_after: 'مانده پس از ثبت',
  delta: 'تغییر موجودی (مثبت یا منفی)',
  reason: 'دلیل',
  request_id: 'شناسه عملیات',
  requested_by_id: 'درخواست کننده',
  supplier_name: 'نام تأمین کننده',
  supplier_reference: 'ارجاع تأمین کننده',
  order_id: 'سفارش',
  lines: 'ردیف‌ها',
  item_id: 'کالا',
  kind: 'نوع سند',
  amount: 'مبلغ',
  currency: 'واحد پول',
  paid_amount: 'پرداخت شده',
  reference: 'ارجاع',
  effective_at: 'زمان مؤثر',
  record_id: 'سند مالی',
  reverses_id: 'برگشت پرداخت',
  source_amount: 'مبلغ مبدأ',
  converted_amount: 'مبلغ تبدیل شده',
  source_currency: 'ارز مبدأ',
  target_currency: 'ارز مقصد',
  category_id: 'دسته ضمانت',
  item_reference: 'مشخصات / شماره کالا',
  coverage: 'شرایط پوشش',
  coverage_id: 'پوشش ضمانت',
  valid_from: 'آغاز اعتبار',
  valid_until: 'پایان اعتبار',
  summary: 'خلاصه',
  inquiry_id: 'استعلام ضمانت',
  decision_reason: 'دلیل تصمیم',
  reviewed_by_id: 'بررسی کننده',
  submitted_by_id: 'ارسال کننده',
  decided_by_id: 'تصمیم گیرنده',
  decided_at: 'زمان تصمیم',
  reviewed_at: 'زمان بررسی',
  configured_by_id: 'تنظیم کننده',
  username: 'نام کاربری',
  password: 'رمز عبور',
  full_name: 'نام و نام خانوادگی',
  job_title: 'عنوان شغلی',
  department_id: 'واحد سازمانی',
  user_id: 'کاربر',
  is_lead: 'سرپرست تیم',
  members: 'اعضای تیم',
  joined_at: 'زمان عضویت',
  roles: 'نقش‌ها',
  role_ids: 'نقش‌ها',
  permissions: 'مجوزها',
  is_superuser: 'ابرکاربر',
  must_change_password: 'تغییر رمز در ورود بعدی',
  locked_until: 'قفل تا',
  last_login_at: 'آخرین ورود',
  new_password: 'رمز عبور جدید',
  current_password: 'رمز عبور فعلی',
  item_type_ids: 'سازهای قابل پذیرش',
  action: 'عملیات',
  entity_type: 'نوع موجودیت',
  entity_id: 'شناسه موجودیت',
  ip_address: 'نشانی شبکه',
  details: 'جزئیات',
  total: 'تعداد کل',
  repairs: 'تعمیرات',
  purchasing: 'خرید',
  production: 'تولید',
  sales: 'فروش',
  limit: 'تعداد در صفحه',
  offset: 'شروع صفحه',
  since: 'از زمان',
  until: 'تا زمان',
  from_time: 'از زمان',
  to_time: 'تا زمان',
};
export const values: Record<string, string> = {
  note: 'یادداشت',
  material: 'مصرف مواد',
  labor: 'نیروی کار',
  low: 'کم',
  normal: 'عادی',
  high: 'زیاد',
  urgent: 'فوری',
  customers: 'مشتریان',
  finance: 'مالی',
  repairs: 'تعمیرات',
  production: 'تولید',
  sales: 'فروش',
  received: 'دریافت شده',
  diagnosed: 'تشخیص داده شده',
  approved: 'تأیید شده',
  in_progress: 'در حال انجام',
  quality_control: 'کنترل کیفیت',
  ready_for_handover: 'آماده تحویل',
  handed_over: 'تحویل شده',
  cancelled: 'لغو شده',
  planned: 'برنامه ریزی شده',
  completed: 'تکمیل شده',
  ordered: 'سفارش داده شده',
  open: 'باز',
  fulfilled: 'تحویل شده',
  submitted: 'ثبت شده',
  in_review: 'در حال بررسی',
  rejected: 'رد شده',
  draft: 'پیش نویس',
  void: 'باطل شده',
  invoice: 'صورتحساب',
  income: 'درآمد',
  expense: 'هزینه',
  pending: 'در انتظار',
  IRR: 'ریال ایران (IRR)',
  IRT: 'تومان ایران (IRT)',
  USD: 'دلار آمریکا (USD)',
};
export const label = (key: string) => labels[key] ?? key;
export const valueLabel = (key: string) => values[key] ?? key;
export const asciiDigits = (text: string) =>
  text
    .replace(/[۰-۹٠-٩]/g, (c) =>
      String('۰۱۲۳۴۵۶۷۸۹'.includes(c) ? '۰۱۲۳۴۵۶۷۸۹'.indexOf(c) : '٠١٢٣٤٥٦٧٨٩'.indexOf(c)),
    )
    .replace(/٫/g, '.')
    .replace(/[٬,]/g, '');
export const persianDigits = (text: string | number) =>
  String(text).replace(/\d/g, (c) => '۰۱۲۳۴۵۶۷۸۹'[Number(c)]);
export function exactNumber(value: string | number) {
  const decimal = new Decimal(value);
  const [whole, fraction] = decimal.toFixed().split('.');
  return persianDigits(
    whole.replace(/\B(?=(\d{3})+(?!\d))/g, '٬') + (fraction ? '٫' + fraction : ''),
  );
}
export function money(amount: string | number, currency: string) {
  return `${exactNumber(amount)} ${valueLabel(currency)}`;
}
export const displayDate = (value: string) =>
  new Intl.DateTimeFormat('fa-IR-u-ca-persian', {
    dateStyle: 'medium',
    timeStyle: 'short',
    timeZone: 'Asia/Tehran',
  }).format(new Date(value));
export function dateInput(value: string) {
  const d = toCalendar(fromDate(new Date(value), 'Asia/Tehran'), new PersianCalendar());
  return `${d.year}/${String(d.month).padStart(2, '0')}/${String(d.day).padStart(2, '0')} ${String(d.hour).padStart(2, '0')}:${String(d.minute).padStart(2, '0')}`;
}
export function utcFromPersian(value: string) {
  const match = asciiDigits(value).match(/^(\d{4})\/(\d{1,2})\/(\d{1,2})\s+(\d{1,2}):(\d{2})$/);
  if (!match) throw new Error('تاریخ شمسی را به صورت ۱۴۰۵/۰۱/۰۱ ۱۴:۳۰ وارد کنید.');
  const [year, month, day, hour, minute] = match.slice(1).map(Number);
  const d = new CalendarDateTime(new PersianCalendar(), year, month, day, hour, minute);
  if (
    d.year !== year ||
    d.month !== month ||
    d.day !== day ||
    d.hour !== hour ||
    d.minute !== minute
  )
    throw new Error('تاریخ یا ساعت معتبر نیست.');
  return toZoned(toCalendar(d, new GregorianCalendar()), 'Asia/Tehran', 'reject')
    .toDate()
    .toISOString();
}
