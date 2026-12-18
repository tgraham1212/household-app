// A table of rows and columns (requirement 7.9): quiet column headings over a
// rule, banded rows, right-aligned figures, an optional selected row and an
// optional total row closed by a double rule.

import { Fragment, type MouseEvent, type ReactNode } from "react";

import styles from "./DataTable.module.css";

export interface Column<Row> {
  id: string;
  /** The column's heading. */
  header: ReactNode;
  /** Columns of figures are set to the right so their digits line up. */
  align?: "left" | "right";
  /** Set on the column that names each row, so it is announced with the row's figures. */
  rowHeader?: boolean;
  /** What to show in this column for a row. */
  cell: (row: Row) => ReactNode;
  /**
   * A fixed width, such as "96px". When any column has one, the columns keep their
   * widths whatever their rows hold, so tables stacked under one another line up.
   */
  width?: string;
  /** Set on the column the list is sorted by, for screen readers (see ColumnHeading). */
  sort?: "ascending" | "descending";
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
  /**
   * Called when a row is clicked anywhere. The row should still hold a button that does the
   * same, so it can be reached from the keyboard; a click on any button, link or field in
   * the row is left to it.
   */
  onRowClick?: (row: Row) => void;
  /** The total row: what to show under each column, by column id. */
  total?: Record<string, ReactNode>;
  /**
   * Draw the column headings. Tables stacked under one another, such as the
   * groups of a list, draw them once; the others keep them for screen readers.
   */
  showHeadings?: boolean;
  /** Rows to mark with a faint accent band, such as those still to sort (requirement 11.39). */
  isMarked?: (row: Row) => boolean;
  /**
   * A small row naming a group, drawn above a row that starts one (requirement 11.41). Given a
   * row and the one before it on the page, or null for the first; return nothing to draw no row.
   */
  groupRow?: (row: Row, previous: Row | null) => ReactNode;
}

export function DataTable<Row>({
  caption,
  columns,
  rows,
  rowKey,
  selectedKey,
  onRowClick,
  total,
  showHeadings = true,
  isMarked,
  groupRow,
}: DataTableProps<Row>) {
  const clicked = (row: Row) => (event: MouseEvent<HTMLTableRowElement>) => {
    if ((event.target as HTMLElement).closest("button, a, input, select, textarea, label")) return;
    onRowClick?.(row);
  };
  return (
    <table className={styles.table} data-fixed={columns.some((column) => column.width) ? "" : undefined}>
      <caption className={styles.caption}>{caption}</caption>
      {columns.some((column) => column.width) && (
        <colgroup>
          {columns.map(({ id, width }) => (
            <col key={id} style={width ? { width } : undefined} />
          ))}
        </colgroup>
      )}
      <thead className={showHeadings ? undefined : styles.unseen}>
        <tr>
          {columns.map(({ id, header, align = "left", sort }) => (
            <th key={id} scope="col" className={styles.heading} data-align={align} aria-sort={sort}>
              {header}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {rows.map((row, at) => {
          const key = rowKey(row);
          const group = groupRow?.(row, at === 0 ? null : rows[at - 1]);
          return (
            <Fragment key={key}>
              {group && (
                <tr className={styles.group}>
                  <th scope="colgroup" colSpan={columns.length}>
                    {group}
                  </th>
                </tr>
              )}
              <tr
                className={styles.row}
                aria-current={key === selectedKey ? "true" : undefined}
                data-choosable={onRowClick ? "" : undefined}
                data-marked={isMarked?.(row) ? "" : undefined}
                onClick={onRowClick ? clicked(row) : undefined}
              >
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
            </Fragment>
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
