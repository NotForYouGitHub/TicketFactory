// Small helpers for building the page.

/**
 * Makes one HTML element: el("p", { className: "note" }, "Hello").
 * Text is always added as plain text, never as HTML, so code pasted into a
 * ticket shows up as words and can't run.
 */
export function el<K extends keyof HTMLElementTagNameMap>(
  tag: K,
  props: Partial<HTMLElementTagNameMap[K]> = {},
  ...children: (Node | string)[]
): HTMLElementTagNameMap[K] {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children);
  return node;
}

export function field(label: string, input: HTMLElement, hint = ""): HTMLLabelElement {
  return el("label", {}, el("span", {}, label), input, ...(hint ? [el("small", {}, hint)] : []));
}

export function select(name: string, options: Record<string, string>, value: string) {
  const node = el("select", { name });
  for (const [key, label] of Object.entries(options)) node.append(new Option(label, key));
  node.value = value;
  return node;
}

/** A form that shows errors and can't be sent twice while it waits. */
export function form(
  submitLabel: string,
  fields: Node[],
  onSubmit: (values: Record<string, string>) => Promise<void>,
  ...extraButtons: HTMLButtonElement[]
): HTMLFormElement {
  const errors = el("div", { className: "errors" });
  errors.setAttribute("role", "alert");
  const submit = el("button", { type: "submit", className: "primary" }, submitLabel);
  const node = el(
    "form", {}, ...fields, errors,
    el("div", { className: "actions" }, ...extraButtons, submit),
  );
  node.addEventListener("submit", async (event) => {
    event.preventDefault();
    submit.disabled = true;
    errors.replaceChildren();
    try {
      await onSubmit(Object.fromEntries(new FormData(node)) as Record<string, string>);
    } catch (error) {
      const reasons = (error as { reasons?: string[] }).reasons ?? [String(error)];
      errors.replaceChildren(...reasons.map((reason) => el("p", {}, reason)));
    } finally {
      submit.disabled = false;
    }
  });
  return node;
}

/** Opens a pop-up window. The callback gets a function that closes it. */
export function openDialog(title: string, build: (close: () => void) => Node[]): void {
  const dialog = el("dialog");
  const heading = el("h2", { id: "dialog-title" }, title);
  dialog.setAttribute("aria-labelledby", heading.id);
  dialog.append(heading, ...build(() => dialog.close()));
  dialog.addEventListener("close", () => dialog.remove());
  document.body.append(dialog);
  dialog.showModal();
}
