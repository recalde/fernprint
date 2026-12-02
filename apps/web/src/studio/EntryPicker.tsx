export type StickerEntry = { id: string; title: string; body: string; icon: string };

const inspiration: StickerEntry[] = [
  ["Make it work", "Progress starts with one small step.", "rocket"],
  ["Keep going", "You are allowed to be a beginner.", "leaf"],
  ["One thing at a time", "Give this moment your attention.", "pin"],
  ["Progress over perfection", "A little better is still better.", "rocket"],
  ["Stay curious", "Ask questions. Try something new.", "browser"],
  ["Take a breath", "Pause. Reset. Begin again.", "leaf"],
  ["You can do hard things", "Trust the next small step.", "rocket"],
  ["Make space", "Rest belongs in the plan, too.", "leaf"],
  ["Choose kindness", "Include yourself.", "leaf"],
  ["Start where you are", "Use what you have.", "pin"],
  ["Create something", "Leave room for play.", "crate"],
  ["Celebrate the small wins", "They add up.", "clipboard"],
].map(([title, body, icon], index) => ({ id: `inspiration-${index}`, title, body, icon }));

const journal: StickerEntry[] = [
  ["Today", "Date / place / a moment to remember", "pin"],
  ["Gratitude", "Three things I am grateful for", "leaf"],
  ["Mood check-in", "How I feel and what I need", "leaf"],
  ["Daily intention", "What matters most today?", "pin"],
  ["Small wins", "Something worth celebrating", "rocket"],
  ["Reflection", "What did I learn?", "browser"],
  ["Habit tracker", "A small habit I want to practice", "clipboard"],
  ["Memory", "A moment I want to keep", "crate"],
  ["Reading notes", "Book / author / a thought to keep", "clipboard"],
  ["Weekly review", "What worked? What comes next?", "browser"],
  ["Brain dump", "Make room for whatever is on my mind", "crate"],
  ["Tomorrow", "One thing to look forward to", "rocket"],
].map(([title, body, icon], index) => ({ id: `journal-${index}`, title, body, icon }));

const icons = [
  ["", "No icon"], ["leaf", "Leaf"], ["rocket", "Rocket"], ["pin", "Pin"],
  ["clipboard", "Clipboard"], ["browser", "Notebook"], ["crate", "Box"],
  ["heart", "Heart"], ["star", "Star"], ["sun", "Sun"], ["moon", "Moon"],
];

export default function EntryPicker({ kind, entries, onChange }: {
  kind: "inspiration" | "journal";
  entries: StickerEntry[];
  onChange: (entries: StickerEntry[]) => void;
}) {
  const presets = kind === "journal" ? journal : inspiration;
  const update = (index: number, patch: Partial<StickerEntry>) =>
    onChange(entries.map((entry, i) => i === index ? { ...entry, ...patch } : entry));
  return (
    <div>
      <fieldset>
        <legend>{kind === "journal" ? "Add journaling labels" : "Include reminders"}</legend>
        <p className="muted">Choose several to include on one sticker. Edit any words or icons below.</p>
        <div className="preset-grid">
          {presets.map((preset) => {
            const selected = entries.some((entry) => entry.id === preset.id);
            return (
              <label className="check-choice" key={preset.id}>
                <input type="checkbox" checked={selected} disabled={!selected && entries.length >= 20}
                  onChange={() => onChange(selected
                    ? entries.filter((entry) => entry.id !== preset.id)
                    : [...entries, { ...preset }])} />
                {preset.title}
              </label>
            );
          })}
        </div>
      </fieldset>
      {entries.map((entry, index) => (
        <fieldset className="entry-card" key={entry.id}>
          <legend>{kind === "journal" ? "Label" : "Reminder"} {index + 1}</legend>
          <label>Heading
            <input aria-label="Heading" value={entry.title} maxLength={120} onChange={(e) => update(index, { title: e.target.value })} />
          </label>
          <label>{kind === "journal" ? "Prompt or notes" : "Words"}
            <textarea aria-label={kind === "journal" ? "Prompt or notes" : "Words"} rows={3} value={entry.body} maxLength={500}
              onChange={(e) => update(index, { body: e.target.value })} />
          </label>
          <label>Icon
            <select aria-label="Icon" value={entry.icon} onChange={(e) => update(index, { icon: e.target.value })}>
              {icons.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
            </select>
          </label>
          <div className="entry-actions">
            <button type="button" className="secondary" disabled={index === 0} onClick={() => {
              const next = [...entries];
              [next[index - 1], next[index]] = [next[index], next[index - 1]];
              onChange(next);
            }}>Move up</button>
            <button type="button" className="secondary"
              onClick={() => onChange(entries.filter((_, i) => i !== index))}>Remove</button>
          </div>
        </fieldset>
      ))}
      <button type="button" className="secondary" disabled={entries.length >= 20}
        onClick={() => onChange([...entries, {
          id: `custom-${Date.now()}-${Math.random().toString(36).slice(2)}`,
          title: "My label", body: "", icon: "",
        }])}>Add custom {kind === "journal" ? "label" : "reminder"}</button>
      <p className="muted">{entries.length} / 20 selected</p>
    </div>
  );
}
