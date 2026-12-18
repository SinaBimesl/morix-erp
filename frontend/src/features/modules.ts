import { operation, type Operation } from '@/api/runtime';
export type Module = {
  key: string;
  title: string;
  singular: string;
  path: string;
  group: string;
  columns: string[];
  hint?: string;
};
export const modules: Module[] = [
  {
    key: 'invoice-templates',
    title: 'قالب‌های فاکتور',
    singular: 'قالب فاکتور',
    path: '/invoice-templates',
    group: 'ضمانت و مالی',
    columns: ['name', 'version', 'is_archived'],
  },
  {
    key: 'tasks',
    title: 'وظایف من',
    singular: 'وظیفه',
    path: '/tasks',
    group: 'عملیات کارگاه',
    columns: ['title', 'assignee_ids', 'priority', 'deadline', 'status'],
    hint: 'وظایف ایجاد شده یا واگذار شده به شما. واگذاری به همکاران به مجوز نظارت نیاز دارد.',
  },
  {
    key: 'task-oversight',
    title: 'نظارت بر وظایف',
    singular: 'وظیفه',
    path: '/tasks/oversight',
    group: 'مدیریت',
    columns: ['title', 'assignee_ids', 'priority', 'deadline', 'status'],
  },
  {
    key: 'repairs',
    title: 'تعمیرات',
    singular: 'پذیرش تعمیر',
    path: '/repair-orders',
    group: 'عملیات کارگاه',
    columns: ['item_description', 'customer_id', 'status', 'created_at'],
    hint: 'پذیرش ← تشخیص ← تأیید ← تعمیر ← کنترل کیفیت ← تحویل. ثبت مالی و مصرف انبار جداگانه انجام می‌شود.',
  },
  {
    key: 'customers',
    title: 'مشتریان',
    singular: 'مشتری',
    path: '/customers',
    group: 'عملیات کارگاه',
    columns: ['display_name', 'phone', 'contact_channel_id', 'is_active'],
  },
  {
    key: 'equipment',
    title: 'تجهیزات و نگهداری',
    singular: 'تجهیز',
    path: '/equipment',
    group: 'عملیات کارگاه',
    columns: ['code', 'name', 'equipment_type_id', 'is_active'],
  },
  {
    key: 'maintenance-due',
    title: 'نگهداری سررسید شده',
    singular: 'کار سررسید شده',
    path: '/equipment/maintenance-due',
    group: 'عملیات کارگاه',
    columns: ['equipment_id', 'task_id', 'next_due_at', 'interval_days'],
  },
  {
    key: 'inventory',
    title: 'انبار مرکزی',
    singular: 'کالای انبار',
    path: '/inventory/items',
    group: 'تأمین و تولید',
    columns: ['supply_id', 'product_id', 'unit', 'balance'],
    hint: 'همه کالاها در انبار مرکزی هستند. رسید خرید و تکمیل تولید به صورت خودکار موجودی را تغییر نمی‌دهند.',
  },
  {
    key: 'purchase-requests',
    title: 'درخواست‌های خرید',
    singular: 'درخواست خرید',
    path: '/purchase-requests',
    group: 'تأمین و تولید',
    columns: ['created_at', 'requested_by_id', 'is_cancelled', 'order_id', 'notes'],
  },
  {
    key: 'purchase-orders',
    title: 'سفارش‌های خرید',
    singular: 'سفارش خرید',
    path: '/purchase-orders',
    group: 'تأمین و تولید',
    columns: ['supplier_name', 'supplier_reference', 'status', 'created_at'],
  },
  {
    key: 'production',
    title: 'تولید',
    singular: 'سفارش تولید',
    path: '/production-orders',
    group: 'تأمین و تولید',
    columns: ['product_id', 'quantity', 'completed_quantity', 'status'],
    hint: 'مقدار تکمیل شده تجمعی است. برای تکمیل سفارش، مقدار تولید باید برابر مقدار سفارش باشد.',
  },
  {
    key: 'sales',
    title: 'فروش',
    singular: 'سفارش فروش',
    path: '/sales-orders',
    group: 'تأمین و تولید',
    columns: ['customer_id', 'status', 'created_at', 'notes'],
    hint: 'تحویل فروش، خروج انبار و ثبت مالی هر کدام اقدام مستقلی هستند.',
  },
  {
    key: 'warranty-inquiries',
    title: 'استعلام ضمانت',
    singular: 'استعلام ضمانت',
    path: '/warranty-inquiries',
    group: 'ضمانت و مالی',
    columns: ['customer_id', 'summary', 'is_archived', 'created_at'],
  },
  {
    key: 'warranty-coverages',
    title: 'پوشش‌های ضمانت',
    singular: 'پوشش ضمانت',
    path: '/warranty-coverages',
    group: 'ضمانت و مالی',
    columns: ['customer_id', 'item_reference', 'valid_until', 'is_archived'],
    hint: 'مدت و شرایط را کارکنان مجاز تعیین می‌کنند. شرایط ثبت شده تغییر نمی‌کند. پوشش قبلی را بایگانی و پوشش جایگزین ایجاد کنید.',
  },
  {
    key: 'warranty-claims',
    title: 'ادعاهای ضمانت',
    singular: 'ادعای ضمانت',
    path: '/warranty-claims',
    group: 'ضمانت و مالی',
    columns: ['customer_id', 'summary', 'status', 'created_at'],
    hint: 'استحقاق ضمانت به صورت دستی بررسی می‌شود. تأیید یا رد به دلیل تصمیم نیاز دارد.',
  },
  {
    key: 'finance',
    title: 'اسناد مالی',
    singular: 'سند مالی',
    path: '/finance/records',
    group: 'ضمانت و مالی',
    columns: ['description', 'kind', 'amount', 'currency', 'paid_amount', 'status'],
    hint: 'مدیریت مالی سبک بدون حسابداری دوطرفه. ریال، تومان و دلار مستقل هستند. نرخ ثابت هر تومان برابر ۱۰ ریال فقط در تبدیل صریح اعمال می‌شود.',
  },
  ...[
    ['product-categories', 'محصولات'],
    ['supplies', 'مواد مصرفی'],
    ['repair-item-types', 'انواع ساز قابل تعمیر'],
    ['repair-services', 'خدمات تعمیر'],
    ['equipment-types', 'انواع تجهیز'],
    ['maintenance-tasks', 'کارهای نگهداری'],
    ['warranty-categories', 'دسته‌های ضمانت'],
    ['contact-channels', 'راه‌های آشنایی'],
  ].map(([key, title]) => ({
    key,
    title,
    singular: title,
    path: '/catalog/' + key,
    group: 'اطلاعات پایه',
    columns: ['code', 'name_fa', 'name', 'is_active'],
  })),
  {
    key: 'departments',
    title: 'واحدهای سازمانی',
    singular: 'واحد سازمانی',
    path: '/departments',
    group: 'مدیریت',
    columns: ['code', 'name', 'is_active'],
  },
  {
    key: 'teams',
    title: 'تیم‌ها',
    singular: 'تیم',
    path: '/teams',
    group: 'مدیریت',
    columns: ['name', 'department_id', 'is_active'],
  },
  {
    key: 'users',
    title: 'کاربران',
    singular: 'کاربر',
    path: '/users',
    group: 'مدیریت',
    columns: ['full_name', 'username', 'department_id', 'is_active'],
  },
  {
    key: 'roles',
    title: 'نقش‌ها',
    singular: 'نقش',
    path: '/roles',
    group: 'مدیریت',
    columns: ['code', 'name', 'description'],
  },
  {
    key: 'permissions',
    title: 'فهرست مجوزها',
    singular: 'مجوز',
    path: '/permissions',
    group: 'مدیریت',
    columns: ['module_title_fa', 'title_fa', 'description_fa', 'code'],
  },
  {
    key: 'audit',
    title: 'رویدادهای حسابرسی',
    singular: 'رویداد',
    path: '/audit-events',
    group: 'مدیریت',
    columns: ['occurred_at', 'action', 'actor_id', 'entity_type', 'entity_id'],
  },
];
export const moduleByKey = (key: string) => modules.find((m) => m.key === key);
export const apiPath = (m: Module) => '/api/v1' + m.path;
export const listOperation = (m: Module) => operation('get', apiPath(m));
export function detailPath(m: Module) {
  if (m.key === 'task-oversight') return '/api/v1/tasks/{task_id}';
  return Object.keys(importedOperations)
    .find(
      (key) =>
        key.startsWith('GET ' + apiPath(m) + '/{') &&
        key.split('/').length === apiPath(m).split('/').length + 1,
    )
    ?.slice(4);
}
import { contract } from '@/api/runtime';
const importedOperations = contract.operations;
export function detailOperation(m: Module) {
  const path = detailPath(m);
  return path ? operation('get', path) : undefined;
}
export function pathValues(op: Operation, id: string) {
  const first = op.path.match(/\{([^}]+)\}/)?.[1];
  return first ? { [first]: id } : {};
}
export const actionLabels: Record<string, string> = {
  patch: 'ویرایش',
  delete: 'حذف',
  post: 'ثبت',
  put: 'ثبت',
  notes: 'یادداشت‌ها',
  assignees: 'مسئولان کار',
  worklog: 'یادداشت، مصرف مواد و نیروی کار',
  costs: 'هزینه‌های داخلی',
  cancel: 'لغو درخواست',
  archive: 'بایگانی یا بازگرداندن',
  order: 'صدور سفارش خرید',
  history: 'تاریخچه مراحل',
  maintenance: 'سابقه سرویس',
  'maintenance-schedules': 'برنامه‌های نگهداری',
  movements: 'گردش موجودی',
  payments: 'پرداخت‌ها',
  reversals: 'برگشت پرداخت',
  status: 'تغییر وضعیت',
  members: 'عضویت تیم',
  'reset-password': 'بازنشانی رمز عبور',
  roles: 'تخصیص نقش',
  unlock: 'باز کردن قفل',
  'item-types': 'تعیین سازهای قابل پذیرش',
};
export function actionTitle(op: Operation) {
  if (op.path.includes('/members/'))
    return op.method === 'delete' ? 'حذف عضو تیم' : 'افزودن یا ویرایش عضو تیم';
  if (op.method === 'patch' && op.path.includes('/maintenance-schedules/'))
    return 'ویرایش برنامه نگهداری';
  return (
    actionLabels[
      op.path
        .split('/')
        .filter((p) => !p.startsWith('{'))
        .pop()!
    ] ??
    actionLabels[op.method] ??
    'ثبت'
  );
}
export function childOperations(m: Module) {
  const d = detailPath(m);
  return d
    ? Object.values(contract.operations).filter((o) =>
        o.path.replace(/\{[^}]+\}/g, '{id}').startsWith(d.replace(/\{[^}]+\}/g, '{id}') + '/'),
      )
    : [];
}
export const referenceModules: Record<string, string> = {
  customer_id: 'customers',
  category_id: 'warranty-categories',
  item_type_id: 'repair-item-types',
  item_type_ids: 'repair-item-types',
  service_ids: 'repair-services',
  equipment_type_id: 'equipment-types',
  task_id: 'maintenance-tasks',
  product_id: 'product-categories',
  supply_id: 'supplies',
  department_id: 'departments',
  contact_channel_id: 'contact-channels',
  role_ids: 'roles',
  role_id: 'roles',
  user_id: 'users',
  staff_id: 'users',
  stock_item_id: 'inventory',
  assignee_ids: 'users',
  assignee_id: 'users',
  created_by_id: 'users',
  actor_id: 'users',
  requested_by_id: 'users',
  recorded_by_id: 'users',
  submitted_by_id: 'users',
  reviewed_by_id: 'users',
  decided_by_id: 'users',
  configured_by_id: 'users',
  coverage_id: 'warranty-coverages',
  inquiry_id: 'warranty-inquiries',
  equipment_id: 'equipment',
  permissions: 'permissions',
};

export function canEnter(m: Module, can: (permission: string | null | undefined) => boolean) {
  const create = operation('post', apiPath(m));
  return can(listOperation(m).permission) || (!!create && can(create.permission));
}
