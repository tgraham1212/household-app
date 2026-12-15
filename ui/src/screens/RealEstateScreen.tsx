// Settings, Real estate (requirements 13.1 and 13.2; mock-up round 6 B, without
// rentals). Each property has its own section: its value, its latest RentCast
// estimate and that estimate's date, what is owed on its linked loan, its equity
// and its ZIP code's typical yearly growth, under the choice of where its value
// comes from; then its fields, kept with Save.
// A property is added below the others, and removed after one question.

import { type FormEvent, type ReactNode, useState } from "react";

import { Refusal, type Properties, type Property, type PropertyFields, type PropertyUse, type ValueSource } from "../api/client";
import { Button } from "../components/Button";
import { Notice } from "../components/Notice";
import { Panel } from "../components/Panel";
import { SelectField } from "../components/SelectField";
import { Switch } from "../components/Switch";
import { TextField } from "../components/TextField";
import fieldStyles from "../components/TextField.module.css";
import { formatDay } from "../format/dates";
import styles from "./investments.module.css";
import { dollars, percentText } from "./investmentParts";
import { ZillowCredit } from "./NetWorthScreen";
import own from "./RealEstateScreen.module.css";

export interface RealEstateScreenProps {
  properties: Properties;
  /** Each promise fails with the engine's refusal when a change is not kept. */
  onAdd: (fields: PropertyFields) => Promise<unknown>;
  onChange: (propertyId: number, fields: PropertyFields) => Promise<unknown>;
  onRemove: (propertyId: number) => Promise<unknown>;
}

const NONE = "–";
const NO_ANSWER = "The engine did not answer. Try again.";

const USES: { id: PropertyUse; label: string }[] = [
  { id: "primary", label: "Primary residence" },
  { id: "second", label: "Second home" },
];

const SOURCES: { id: ValueSource; label: string }[] = [
  { id: "rentcast", label: "RentCast estimate" },
  { id: "own", label: "My own value" },
];

const NO_LOAN = "None";

/** What is typed into a property's fields, as text. */
interface Typed {
  name: string;
  use: PropertyUse;
  street: string;
  city: string;
  state: string;
  zip: string;
  value_source: ValueSource;
  beds: string;
  baths: string;
  square_feet: string;
  bought_in: string;
  own_value: string;
  loan: string;
}

/** Cents as dollars to type: 24500000 is "245000", 24500050 is "245000.50". */
function dollarsTyped(minor: number): string {
  return minor % 100 === 0 ? String(minor / 100) : (minor / 100).toFixed(2);
}

/** Each loan's name in the list; a name used twice is told apart by its number. */
function loanLabels(loans: Properties["loans"]): { id: number; label: string }[] {
  return loans.map(({ id, name }) => ({
    id,
    label: loans.filter((loan) => loan.name === name).length > 1 ? `${name} (${id})` : name,
  }));
}

function typedFrom(property: Property, labels: { id: number; label: string }[]): Typed {
  return {
    name: property.name,
    use: property.use,
    street: property.street,
    city: property.city,
    state: property.state,
    zip: property.zip,
    value_source: property.value_source,
    beds: property.beds === null ? "" : String(property.beds),
    baths: property.baths ?? "",
    square_feet: property.square_feet === null ? "" : String(property.square_feet),
    bought_in: property.bought_in ?? "",
    own_value: property.own_value ? dollarsTyped(property.own_value.minor) : "",
    loan: labels.find(({ id }) => id === property.loan_account_id)?.label ?? NO_LOAN,
  };
}

const blank = (use: PropertyUse): Typed => ({
  name: "",
  use,
  street: "",
  city: "",
  state: "",
  zip: "",
  value_source: "rentcast",
  beds: "",
  baths: "",
  square_feet: "",
  bought_in: "",
  own_value: "",
  loan: NO_LOAN,
});

/** A whole number as typed, or null when empty; a refusal in the engine's words otherwise. */
function wholeNumber(text: string, what: string): number | null {
  const trimmed = text.trim().replace(/,/g, "");
  if (!trimmed) return null;
  if (!/^\d+$/.test(trimmed)) throw new Refusal(0, `${what} is a whole number of 0 or more.`);
  return Number(trimmed);
}

/** Dollars as typed, such as "245,000" or "$245000.50", in cents; null when empty. */
function centsOf(text: string): number | null {
  const trimmed = text.trim().replace(/[$,\s]/g, "");
  if (!trimmed) return null;
  if (!/^\d+(\.\d{1,2})?$/.test(trimmed)) throw new Refusal(0, "Your own value is in dollars, such as 245000.");
  return Math.round(Number(trimmed) * 100);
}

/** The fields to send, or a refusal when a number cannot be read. */
function fieldsOf(typed: Typed, labels: { id: number; label: string }[]): PropertyFields {
  return {
    name: typed.name,
    use: typed.use,
    street: typed.street,
    city: typed.city,
    state: typed.state,
    zip: typed.zip,
    value_source: typed.value_source,
    beds: wholeNumber(typed.beds, "Beds"),
    baths: typed.baths.trim() || null,
    square_feet: wholeNumber(typed.square_feet, "Square feet"),
    bought_in: typed.bought_in.trim() || null,
    own_value_minor: centsOf(typed.own_value),
    loan_account_id: labels.find(({ label }) => label === typed.loan)?.id ?? null,
  };
}

const amount = (value: { minor: number } | null) => (value ? dollars(value.minor) : NONE);

/** Value, estimate, owed, equity and typical growth (13.2). */
function Figures({ property }: { property: Property }) {
  const { estimate, growth } = property;
  return (
    <dl className={styles.estimate}>
      <div>
        <dt>Value</dt>
        <dd className={`${styles.big} figures`}>{property.value ? dollars(property.value.minor) : "not known"}</dd>
      </div>
      <div>
        <dt>{estimate ? `Estimate, ${formatDay(estimate.on)}` : "Estimate"}</dt>
        <dd className="figures">{estimate ? dollars(estimate.value.minor) : "none yet"}</dd>
      </div>
      <div>
        <dt>Owed</dt>
        <dd className="figures">{property.loan_account_id === null ? "none" : amount(property.owed)}</dd>
      </div>
      <div>
        <dt>Equity</dt>
        <dd className="figures">{amount(property.equity)}</dd>
      </div>
      <div>
        <dt>Grows, typical</dt>
        <dd className="figures">{growth ? `${percentText(growth.typical)} a year` : "not known"}</dd>
      </div>
    </dl>
  );
}

interface PropertyFormProps {
  start: Typed;
  labels: { id: number; label: string }[];
  /** The words on the button that keeps the fields. */
  saveText: string;
  onSave: (fields: PropertyFields) => Promise<unknown>;
  onSaved?: () => void;
  /** The property's figures, shown under the value source. */
  figures?: ReactNode;
  /** Buttons after Save, such as Remove. */
  children?: ReactNode;
}

function PropertyForm({ start, labels, saveText, onSave, onSaved, figures, children }: PropertyFormProps) {
  const [typed, setTyped] = useState<Typed>(start);
  const [busy, setBusy] = useState(false);
  const [refused, setRefused] = useState<string | null>(null);
  const set = (key: keyof Typed) => (value: string) => setTyped((now) => ({ ...now, [key]: value }));
  const changed = (Object.keys(start) as (keyof Typed)[]).some((key) => typed[key] !== start[key]);

  const save = (event: FormEvent) => {
    event.preventDefault();
    setRefused(null);
    let fields: PropertyFields;
    try {
      fields = fieldsOf(typed, labels);
    } catch (error) {
      setRefused((error as Refusal).message);
      return;
    }
    setBusy(true);
    onSave(fields).then(
      () => {
        setBusy(false);
        onSaved?.();
      },
      (error: unknown) => {
        setBusy(false);
        setRefused(error instanceof Refusal ? error.message : NO_ANSWER);
      },
    );
  };

  const useLabel = USES.find(({ id }) => id === typed.use)?.label ?? USES[0].label;
  return (
    <form className={own.form} onSubmit={save} noValidate>
      {refused && <Notice message={refused} />}
      <div className={own.fields}>
        <div className={`${fieldStyles.field} ${own.choice}`}>
          <span className={fieldStyles.label} aria-hidden="true">
            Value from
          </span>
          <Switch
            label="Value from"
            options={SOURCES}
            value={typed.value_source}
            onChange={(source) => setTyped((now) => ({ ...now, value_source: source }))}
          />
        </div>
        {typed.value_source === "own" && (
          <TextField label="My own value, $" value={typed.own_value} onChange={set("own_value")} />
        )}
      </div>
      {figures}
      <div className={own.fields}>
        <TextField label="Name" value={typed.name} onChange={set("name")} />
        <SelectField
          label="Use"
          options={USES.map(({ label }) => label)}
          value={useLabel}
          onChange={(label) => setTyped((now) => ({ ...now, use: USES.find((use) => use.label === label)?.id ?? now.use }))}
        />
        <SelectField
          label="Loan"
          options={[NO_LOAN, ...labels.map(({ label }) => label)]}
          value={typed.loan}
          onChange={set("loan")}
        />
      </div>
      <div className={own.fields}>
        <div className={own.wide}>
          <TextField label="Street" value={typed.street} onChange={set("street")} />
        </div>
        <TextField label="City" value={typed.city} onChange={set("city")} />
        <div className={own.narrow}>
          <TextField label="State" value={typed.state} onChange={set("state")} />
        </div>
        <div className={own.narrow}>
          <TextField label="ZIP code" value={typed.zip} onChange={set("zip")} />
        </div>
      </div>
      <div className={own.fields}>
        <div className={own.narrow}>
          <TextField label="Beds" value={typed.beds} onChange={set("beds")} />
        </div>
        <div className={own.narrow}>
          <TextField label="Baths" value={typed.baths} onChange={set("baths")} />
        </div>
        <TextField label="Square feet" value={typed.square_feet} onChange={set("square_feet")} />
        <TextField label="Month bought" value={typed.bought_in} onChange={set("bought_in")} hint="YYYY-MM" />
      </div>
      <div className={own.actions}>
        <Button type="submit" disabled={busy || !changed}>
          {saveText}
        </Button>
        {children}
      </div>
    </form>
  );
}

function PropertySection({
  property,
  labels,
  onChange,
  onRemove,
}: {
  property: Property;
  labels: { id: number; label: string }[];
  onChange: (fields: PropertyFields) => Promise<unknown>;
  onRemove: () => Promise<unknown>;
}) {
  const [asking, setAsking] = useState(false);
  const [refused, setRefused] = useState<string | null>(null);
  const remove = () => {
    setRefused(null);
    onRemove().then(
      () => setAsking(false),
      (error: unknown) => {
        setAsking(false);
        setRefused(error instanceof Refusal ? error.message : NO_ANSWER);
      },
    );
  };
  return (
    <Panel title={property.name} note={USES.find(({ id }) => id === property.use)?.label.toLowerCase()}>
      {refused && <Notice message={refused} />}
      <PropertyForm
        start={typedFrom(property, labels)}
        labels={labels}
        saveText="Save"
        onSave={onChange}
        figures={<Figures property={property} />}
      >
        {asking ? (
          <>
            <p className={own.sure}>Remove {property.name} and its estimates? Its loan account stays.</p>
            <Button onClick={remove}>Remove it</Button>
            <Button kind="link" onClick={() => setAsking(false)}>
              Keep it
            </Button>
          </>
        ) : (
          <Button kind="link" onClick={() => setAsking(true)}>
            Remove
          </Button>
        )}
      </PropertyForm>
    </Panel>
  );
}

export function RealEstateScreen({ properties, onAdd, onChange, onRemove }: RealEstateScreenProps) {
  const [adding, setAdding] = useState(false);
  const labels = loanLabels(properties.loans);
  const hasPrimary = properties.properties.some((property) => property.use === "primary");
  return (
    <div className={styles.stack}>
      {properties.properties.length === 0 && !adding && (
        <Panel title="Real estate">
          <p>No properties yet.</p>
        </Panel>
      )}
      {properties.properties.map((property) => (
        <PropertySection
          // New figures or fields from the engine start the section afresh.
          key={`${property.id}:${JSON.stringify(property)}`}
          property={property}
          labels={labels}
          onChange={(fields) => onChange(property.id, fields)}
          onRemove={() => onRemove(property.id)}
        />
      ))}
      {adding ? (
        <Panel title="New property">
          <PropertyForm
            start={blank(hasPrimary ? "second" : "primary")}
            labels={labels}
            saveText="Add it"
            onSave={onAdd}
            onSaved={() => setAdding(false)}
          >
            <Button kind="link" onClick={() => setAdding(false)}>
              Cancel
            </Button>
          </PropertyForm>
        </Panel>
      ) : (
        <div className={own.actions}>
          <Button onClick={() => setAdding(true)}>Add a property</Button>
        </div>
      )}
      {properties.zillow && <ZillowCredit />}
    </div>
  );
}
