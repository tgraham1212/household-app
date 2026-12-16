// Settings, Categories (requirement 11.9): the owner's groups in order with
// what each counts as and its categories, the vendor rules with how many
// transactions each covers, and the bank's labels seen in the last 12 months
// with the category each goes to. Every change here is the owner's own note,
// kept in the profile; nothing is sent to a bank (requirement 11.8).

import { useState, type FormEvent, type ReactNode } from "react";

import { Refusal, type BankLabel, type Categories, type CategoryGroup, type CountsAs } from "../api/client";
import { Button } from "../components/Button";
import { CategorySelect } from "../components/CategorySelect";
import { DataTable } from "../components/DataTable";
import { Notice } from "../components/Notice";
import { Panel } from "../components/Panel";
import { SelectField } from "../components/SelectField";
import { TextField } from "../components/TextField";
import { formatDay } from "../format/dates";
import styles from "./CategoriesScreen.module.css";
import { bankLabelWords } from "./views";
import views from "./views.module.css";

export const COUNTS_AS: Record<CountsAs, string> = {
  spending: "Spending",
  income: "Income",
  not_counted: "Not counted",
};

const COUNTS_AS_IDS = Object.keys(COUNTS_AS) as CountsAs[];
const countsAsFrom = (words: string): CountsAs => COUNTS_AS_IDS.find((id) => COUNTS_AS[id] === words) ?? "spending";

export interface GroupChange {
  name?: string;
  counts_as?: CountsAs;
  /** The group's new place in the order, 1 being first. */
  position?: number;
}

export interface CategoriesScreenProps {
  choices: Categories;
  /**
   * Each change returns the engine's answer. While it is under way nothing
   * else is sent; when it is refused, the screen shows the engine's words
   * beside the form that sent it and keeps what was typed.
   */
  onAddGroup: (name: string, countsAs: CountsAs) => Promise<unknown>;
  onChangeGroup: (groupId: number, change: GroupChange) => Promise<unknown>;
  onAddCategory: (groupId: number, name: string) => Promise<unknown>;
  onRenameCategory: (categoryId: number, name: string) => Promise<unknown>;
  /** Mark a category Essential or Discretionary, Everyday or not (requirement 11.28). */
  onSetCategorySettings: (categoryId: number, settings: { essential?: boolean; everyday?: boolean }) => Promise<unknown>;
  onRemoveRule: (ruleId: number) => Promise<unknown>;
  /** Send a label to a category, or with null to To sort. */
  onMatchLabel: (label: string, categoryId: number | null) => Promise<unknown>;
}

/** Where a refusal is shown: beside the form or table that sent the change. */
type Place = "groups" | "edit" | "add" | "settings" | "rules" | "labels";

function counted(count: number, one: string, many: string): string {
  return `${count.toLocaleString("en-US")} ${count === 1 ? one : many}`;
}

export function CategoriesScreen({
  choices,
  onAddGroup,
  onChangeGroup,
  onAddCategory,
  onRenameCategory,
  onSetCategorySettings,
  onRemoveRule,
  onMatchLabel,
}: CategoriesScreenProps) {
  const { groups, vendor_rules: rules, bank_labels: labels } = choices;
  const [busy, setBusy] = useState(false);
  const [refused, setRefused] = useState<{ place: Place; message: string } | null>(null);
  const [editingId, setEditingId] = useState<number | null>(null);

  /** Send one change; the promise says whether it was taken. */
  const send = (place: Place, change: () => Promise<unknown>): Promise<boolean> => {
    setBusy(true);
    setRefused(null);
    return change().then(
      () => {
        setBusy(false);
        return true;
      },
      (error: unknown) => {
        setBusy(false);
        setRefused({
          place,
          message: error instanceof Refusal ? error.message : "The engine did not answer. Try again.",
        });
        return false;
      },
    );
  };

  const refusal = (place: Place) => (refused?.place === place ? <Notice message={refused.message} /> : null);
  const editing = groups.find((group) => group.id === editingId) ?? null;
  const categoryCount = groups.reduce((sum, group) => sum + group.categories.length, 0);
  const half = Math.ceil(labels.length / 2);

  return (
    <div className={views.stack}>
      <Panel
        title="Groups and categories"
        note={`${counted(groups.length, "group", "groups")}, ${counted(categoryCount, "category", "categories")}`}
      >
        <div className={styles.section}>
          {refusal("groups")}
          <DataTable
            caption="Groups and their categories"
            rows={groups}
            rowKey={(group) => String(group.id)}
            selectedKey={editingId === null ? undefined : String(editingId)}
            columns={[
              { id: "group", header: "Group", rowHeader: true, cell: (group) => group.name },
              {
                id: "counts",
                header: "Counts as",
                cell: (group) => (
                  <select
                    aria-label={`What ${group.name} counts as`}
                    className={`${views.select} ${styles.counts}`}
                    value={group.counts_as}
                    disabled={busy}
                    onChange={(event) =>
                      void send("groups", () => onChangeGroup(group.id, { counts_as: event.target.value as CountsAs }))
                    }
                  >
                    {COUNTS_AS_IDS.map((id) => (
                      <option key={id} value={id}>
                        {COUNTS_AS[id]}
                      </option>
                    ))}
                  </select>
                ),
              },
              {
                id: "categories",
                header: "Categories",
                cell: (group) => <span className={styles.names}>{group.categories.map((c) => c.name).join(", ")}</span>,
              },
              {
                id: "order",
                header: "Order",
                cell: (group) => {
                  const place = groups.indexOf(group) + 1;
                  return (
                    <span className={styles.moves}>
                      <button
                        type="button"
                        className={styles.move}
                        aria-label={`Move ${group.name} up`}
                        title="Move up"
                        disabled={busy || place === 1}
                        onClick={() => void send("groups", () => onChangeGroup(group.id, { position: place - 1 }))}
                      >
                        {"↑"}
                      </button>
                      <button
                        type="button"
                        className={styles.move}
                        aria-label={`Move ${group.name} down`}
                        title="Move down"
                        disabled={busy || place === groups.length}
                        onClick={() => void send("groups", () => onChangeGroup(group.id, { position: place + 1 }))}
                      >
                        {"↓"}
                      </button>
                    </span>
                  );
                },
              },
              {
                id: "change",
                header: "",
                align: "right",
                cell: (group) => (
                  <button
                    type="button"
                    className={styles.link}
                    aria-label={`Change ${group.name}`}
                    aria-expanded={group.id === editingId}
                    onClick={() => {
                      setRefused(null);
                      setEditingId(group.id === editingId ? null : group.id);
                    }}
                  >
                    {group.id === editingId ? "Close" : "Change"}
                  </button>
                ),
              },
            ]}
          />
          {editing && (
            <GroupEditor
              key={editing.id}
              group={editing}
              busy={busy}
              refusal={refusal("edit")}
              onRename={(name) => send("edit", () => onChangeGroup(editing.id, { name }))}
              onRenameCategory={(id, name) => send("edit", () => onRenameCategory(id, name))}
              onAddCategory={(name) => send("edit", () => onAddCategory(editing.id, name))}
              onClose={() => setEditingId(null)}
            />
          )}
          <AddGroup busy={busy} refusal={refusal("add")} onAdd={(name, countsAs) => send("add", () => onAddGroup(name, countsAs))} />
        </div>
      </Panel>

      <Panel title="Essential and everyday" note="spending categories">
        <div className={styles.section}>
          {refusal("settings")}
          {groups
            .filter((group) => group.counts_as === "spending")
            .map((group, index) => (
              <div key={group.id} className={styles.settings}>
                <h3 className={styles.settingsTitle}>{group.name}</h3>
                <DataTable
                  caption={`Settings for ${group.name}`}
                  rows={group.categories}
                  rowKey={(category) => String(category.id)}
                  showHeadings={index === 0}
                  columns={[
                    { id: "category", header: "Category", rowHeader: true, cell: (category) => category.name },
                    {
                      id: "essential",
                      header: "Essential or Discretionary",
                      cell: (category) => (
                        <select
                          aria-label={`${category.name}: Essential or Discretionary`}
                          className={`${views.select} ${styles.counts}`}
                          value={category.essential ? "essential" : "discretionary"}
                          disabled={busy}
                          onChange={(event) =>
                            void send("settings", () =>
                              onSetCategorySettings(category.id, { essential: event.target.value === "essential" }),
                            )
                          }
                        >
                          <option value="essential">Essential</option>
                          <option value="discretionary">Discretionary</option>
                        </select>
                      ),
                    },
                    {
                      id: "everyday",
                      header: "Everyday",
                      cell: (category) => (
                        <input
                          type="checkbox"
                          aria-label={`${category.name}: Everyday`}
                          className={styles.tick}
                          checked={category.everyday}
                          disabled={busy}
                          onChange={(event) =>
                            void send("settings", () => onSetCategorySettings(category.id, { everyday: event.target.checked }))
                          }
                        />
                      ),
                    },
                  ]}
                />
              </div>
            ))}
        </div>
      </Panel>

      <Panel title="Vendor rules" note={counted(rules.length, "vendor", "vendors")}>
        <div className={styles.section}>
          {refusal("rules")}
          {rules.length === 0 ? (
            <p className={views.quiet}>None yet. Choose "Every time" when you change a transaction's category.</p>
          ) : (
            <DataTable
              caption="Vendor rules"
              rows={rules}
              rowKey={(rule) => String(rule.id)}
              columns={[
                { id: "vendor", header: "Vendor", rowHeader: true, cell: (rule) => rule.vendor },
                {
                  id: "category",
                  header: "Category",
                  cell: (rule) =>
                    rule.category ? (
                      <>
                        {rule.category.name} <span className={views.quiet}>in {rule.category.group}</span>
                      </>
                    ) : (
                      <span className={views.toSort}>To sort</span>
                    ),
                },
                {
                  id: "transactions",
                  header: "Transactions",
                  align: "right",
                  cell: (rule) => rule.transactions.toLocaleString("en-US"),
                },
                { id: "set", header: "Set", cell: (rule) => <span className={views.quiet}>{formatDay(rule.set_on)}</span> },
                {
                  id: "remove",
                  header: "",
                  align: "right",
                  cell: (rule) => (
                    <button
                      type="button"
                      className={styles.link}
                      aria-label={`Remove the rule for ${rule.vendor}`}
                      disabled={busy}
                      onClick={() => void send("rules", () => onRemoveRule(rule.id))}
                    >
                      Remove
                    </button>
                  ),
                },
              ]}
            />
          )}
        </div>
      </Panel>

      <Panel title="Bank's labels" note={`${labels.length.toLocaleString("en-US")} seen in the last 12 months`}>
        <div className={styles.section}>
          {refusal("labels")}
          {labels.length === 0 ? (
            <p className={views.quiet}>None seen yet.</p>
          ) : (
            <div className={styles.halves}>
              {[labels.slice(0, half), labels.slice(half)]
                .filter((part) => part.length > 0)
                .map((part, index) => (
                  <LabelTable
                    key={index}
                    labels={part}
                    groups={groups}
                    busy={busy}
                    showHeadings
                    onMatch={(label, categoryId) => void send("labels", () => onMatchLabel(label, categoryId))}
                  />
                ))}
            </div>
          )}
        </div>
      </Panel>
    </div>
  );
}

function LabelTable({
  labels,
  groups,
  busy,
  showHeadings,
  onMatch,
}: {
  labels: BankLabel[];
  groups: CategoryGroup[];
  busy: boolean;
  showHeadings: boolean;
  onMatch: (label: string, categoryId: number | null) => void;
}) {
  return (
    <DataTable
      caption="Bank's labels and your categories"
      rows={labels}
      rowKey={(label) => label.label}
      showHeadings={showHeadings}
      columns={[
        { id: "label", header: "Bank's label", rowHeader: true, cell: (label) => bankLabelWords(label.label) },
        {
          id: "transactions",
          header: "Transactions",
          align: "right",
          cell: (label) => label.transactions.toLocaleString("en-US"),
        },
        {
          id: "category",
          header: "Your category",
          cell: (label) => (
            <CategorySelect
              label={`Category for ${bankLabelWords(label.label)}`}
              hideLabel
              compact
              groups={groups}
              value={label.category ? { kind: "category", id: label.category.id } : null}
              noneLabel="To sort"
              disabled={busy}
              onChange={(choice) => onMatch(label.label, choice?.id ?? null)}
            />
          ),
        },
      ]}
    />
  );
}

function GroupEditor({
  group,
  busy,
  refusal,
  onRename,
  onRenameCategory,
  onAddCategory,
  onClose,
}: {
  group: CategoryGroup;
  busy: boolean;
  refusal: ReactNode;
  onRename: (name: string) => Promise<boolean>;
  onRenameCategory: (categoryId: number, name: string) => Promise<boolean>;
  onAddCategory: (name: string) => Promise<boolean>;
  onClose: () => void;
}) {
  const [name, setName] = useState(group.name);
  const [categoryId, setCategoryId] = useState<number | null>(group.categories[0]?.id ?? null);
  const [categoryName, setCategoryName] = useState("");
  const [newCategory, setNewCategory] = useState("");
  const chosen = group.categories.find((category) => category.id === categoryId) ?? null;

  const submit = (work: () => void) => (event: FormEvent) => {
    event.preventDefault();
    work();
  };

  return (
    <section aria-label={`Change ${group.name}`} className={styles.editor}>
      <h3 className={styles.editorTitle}>{group.name}</h3>
      {refusal}
      <form className={styles.form} onSubmit={submit(() => void onRename(name.trim()))}>
        <TextField label="Group name" value={name} onChange={setName} />
        <Button type="submit" disabled={busy || name.trim() === "" || name.trim() === group.name}>
          Rename group
        </Button>
      </form>
      {group.categories.length > 0 && (
        <form
          className={styles.form}
          onSubmit={submit(() => {
            if (chosen === null) return;
            void onRenameCategory(chosen.id, categoryName.trim()).then((taken) => taken && setCategoryName(""));
          })}
        >
          <SelectField
            label="Category"
            options={group.categories.map((category) => category.name)}
            value={chosen?.name ?? ""}
            onChange={(chosenName) =>
              setCategoryId(group.categories.find((category) => category.name === chosenName)?.id ?? null)
            }
          />
          <TextField label="New name" value={categoryName} onChange={setCategoryName} />
          <Button type="submit" disabled={busy || categoryName.trim() === ""}>
            Rename category
          </Button>
        </form>
      )}
      <form
        className={styles.form}
        onSubmit={submit(() => void onAddCategory(newCategory.trim()).then((taken) => taken && setNewCategory("")))}
      >
        <TextField label={`New category in ${group.name}`} value={newCategory} onChange={setNewCategory} />
        <Button type="submit" disabled={busy || newCategory.trim() === ""}>
          Add category
        </Button>
      </form>
      <div>
        <Button kind="link" onClick={onClose}>
          Done
        </Button>
      </div>
    </section>
  );
}

function AddGroup({
  busy,
  refusal,
  onAdd,
}: {
  busy: boolean;
  refusal: ReactNode;
  onAdd: (name: string, countsAs: CountsAs) => Promise<boolean>;
}) {
  const [name, setName] = useState("");
  const [countsAs, setCountsAs] = useState<CountsAs>("spending");

  return (
    <div className={styles.add}>
      {refusal}
      <form
        className={styles.form}
        onSubmit={(event) => {
          event.preventDefault();
          void onAdd(name.trim(), countsAs).then((taken) => taken && setName(""));
        }}
      >
        <TextField label="New group" value={name} onChange={setName} />
        <SelectField
          label="Counts as"
          options={COUNTS_AS_IDS.map((id) => COUNTS_AS[id])}
          value={COUNTS_AS[countsAs]}
          onChange={(chosen) => setCountsAs(countsAsFrom(chosen))}
        />
        <Button type="submit" disabled={busy || name.trim() === ""}>
          Add group
        </Button>
      </form>
    </div>
  );
}
