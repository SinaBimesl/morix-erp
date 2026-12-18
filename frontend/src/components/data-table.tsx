import { useMemo } from 'react';
import type { ReactNode } from 'react';
import { createColumnHelper, tableFeatures, useTable } from '@tanstack/react-table';
import type { Row } from '@/api/runtime';
import { label, persianDigits } from '@/lib/i18n';
const features = tableFeatures({});
const helper = createColumnHelper<typeof features, Row>();
export function DataTable({
  data,
  columns,
  render,
  action,
  caption,
}: {
  data: Row[];
  columns: string[];
  render: (field: string, value: unknown) => ReactNode;
  action?: (row: Row) => ReactNode;
  caption: string;
}) {
  const defs = useMemo(
    () =>
      helper.columns([
        ...columns.map((key) =>
          helper.accessor((row) => row[key], {
            id: key,
            header: label(key),
            cell: (ctx) => render(key, ctx.getValue()),
          }),
        ),
        ...(action
          ? [
              helper.display({
                id: 'actions',
                header: 'عملیات',
                cell: (ctx) => action(ctx.row.original),
              }),
            ]
          : []),
      ]),
    [columns, render, action],
  );
  const table = useTable({
    features,
    columns: defs,
    data,
    getRowId: (row, index) => String(row.id ?? row.code ?? index),
  });
  return (
    <div className="table-scroll" tabIndex={0} role="region" aria-label={caption}>
      <table>
        <caption className="sr-only">
          {caption}، {persianDigits(data.length)} ردیف در این صفحه
        </caption>
        <thead>
          {table.getHeaderGroups().map((group) => (
            <tr key={group.id}>
              {group.headers.map((header) => (
                <th key={header.id} scope="col">
                  <table.FlexRender header={header} />
                </th>
              ))}
            </tr>
          ))}
        </thead>
        <tbody>
          {table.getRowModel().rows.map((row) => (
            <tr key={row.id}>
              {row.getAllCells().map((cell) => (
                <td key={cell.id}>
                  <table.FlexRender cell={cell} />
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      {!data.length && (
        <div className="state">
          <p>هنوز موردی ثبت نشده است.</p>
        </div>
      )}
    </div>
  );
}
