// A table of rows and columns (requirement 7.9): quiet column headings over a
// rule, banded rows, right-aligned figures, an optional selected row and an
// optional total row closed by a double rule.

import type { ReactNode } from "react";

import styles from "./DataTable.module.css";

export interface Column<Row> {
  id: string;
  /** The column's heading. */
  header: string;
  /** Columns of figures are set to the right so their digits line up. */
  align?: "left" | "right";
  /** Set on the column that names each row, so it is announced with the row's figures. */
  rowHeader?: boolean;
  /** What to show in this column for a row. */
  cell: (row: Row) => ReactNode;
}

export interface DataTableProps<Row> {
  /** What the table shows. Read out by screen readers; not drawn. */
  caption: string;
  columns: Column<Row>[];
  rows: Row[];
  /** A name that is different for every row. */
  rowKey: (row: Row) => string;
  /** The key of the row to mark as selected. */
  selectedKey?: string;
  /** The total row: what to show under each column, by column id. */
  total?: Record<string, ReactNode>;
  /**
   * Draw the column headings. Tables stacked under one another, such as the
   * groups of a list, draw them once; the others keep them for screen readers.
   */
  showHeadings?: boolean;
}

export function DataTable<Row>({
  caption,
  columns,
  rows,
  rowKey,
  selectedKey,
  total,
  showHeadings = true,
}: DataTableProps<Row>) {
  return (
    <table className={styles.table}>
      <caption className={styles.caption}>{caption}</caption>
      <thead className={showHeadings ? undefined : styles.unseen}>
        <tr>
          {columns.map(({ id, header, align = "left" }) => (
            <th key={id} scope="col" className={styles.heading} data-align={align}>
              {header}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {rows.map((row) => {
          const key = rowKey(row);
          return (
            <tr key={key} className={styles.row} aria-current={key === selectedKey ? "true" : undefined}>
              {columns.map(({ id, align = "left", rowHeader, cell }) =>
                rowHeader ? (
                  <th key={id} scope="row" className={styles.cell} data-align={align}>
                    {cell(row)}
                  </th>
                ) : (
                  <td key={id} className={styles.cell} data-align={align}>
                    {cell(row)}
                  </td>
                ),
              )}
            </tr>
          );
        })}
      </tbody>
      {total && (
        <tfoot>
          <tr data-total="true">
            {columns.map(({ id, align = "left", rowHeader }) =>
              rowHeader ? (
                <th key={id} scope="row" className={styles.cell} data-align={align}>
                  {total[id]}
                </th>
              ) : (
                <td key={id} className={styles.cell} data-align={align}>
                  {total[id]}
                </td>
              ),
            )}
          </tr>
        </tfoot>
      )}
    </table>
  );
}
