import * as api from "./api.js";
import type { Project, Status, Ticket } from "./api.js";
import { el, field, form, openDialog, select } from "./dom.js";

const TYPES = { bug: "Bug", task: "Task", todo: "To-do" };

const STATUSES: Record<Status, string> = {
  suggested: "Suggested",
  new: "New",
  analysing: "Analysing",
  fixing: "Fixing",
  waiting: "Waiting for approval",
  needs_you: "Needs you",
  approved: "Approved",
  merged: "Merged",
  rejected: "Rejected",
  dismissed: "Dismissed",
};

// Ten statuses is too many columns, so the board groups them by who acts next.
const COLUMNS: { title: string; empty: string; statuses: Status[] }[] = [
  { title: "New", empty: "No new tickets.", statuses: ["new"] },
  { title: "In progress", empty: "Nothing being worked on.", statuses: ["analysing", "fixing"] },
  {
    title: "Needs you",
    empty: "Nothing is waiting on you.",
    statuses: ["suggested", "waiting", "needs_you", "approved"],
  },
  { title: "Done", empty: "Nothing finished yet.", statuses: ["merged", "rejected", "dismissed"] },
];

const app = document.querySelector<HTMLDivElement>("#app")!;

/** Reloading clears every ticket from the page's memory. */
function restart(): void {
  history.replaceState(null, "", "/");
  location.reload();
}

// --- Logging in ---

function showLogin(mode: "login" | "signup" = "login"): void {
  const isNew = mode === "signup";
  const email = el("input", {
    name: "email", type: "email", required: true, autocomplete: "username", maxLength: 254,
  });
  const password = el("input", {
    name: "password", type: "password", required: true, maxLength: 128,
    autocomplete: isNew ? "new-password" : "current-password",
  });
  if (isNew) password.minLength = 12;

  app.replaceChildren(
    el(
      "main", { className: "gate" },
      el("h1", {}, "TicketFactory"),
      el(
        "section", { className: "tag" },
        el("h2", {}, isNew ? "Create an account" : "Log in"),
        form(
          isNew ? "Create account" : "Log in",
          [
            field("Email", email),
            field("Password", password, isNew ? "At least 12 characters." : ""),
          ],
          async (values) => {
            await (isNew ? api.signUp : api.logIn)(values.email!, values.password!);
            await showApp();
          },
        ),
        el(
          "button",
          { type: "button", className: "link", onclick: () => showLogin(isNew ? "login" : "signup") },
          isNew ? "I already have an account" : "Create an account",
        ),
      ),
    ),
  );
  email.focus();
}

// --- The board ---

async function showApp(): Promise<void> {
  const [me, projects] = await Promise.all([api.getMe(), api.getProjects()]);
  const wanted = Number(location.hash.slice(1));
  const current = projects.find((p) => p.id === wanted) ?? projects[0];
  const tickets = current ? await api.getTickets(current.id) : [];

  app.replaceChildren(
    el(
      "header", {},
      el("h1", {}, "TicketFactory"),
      ...(current ? [projectPicker(projects, current)] : []),
      el(
        "div", { className: "account" },
        el("span", {}, me.email ?? ""),
        el(
          "button",
          { type: "button", className: "link", onclick: () => run(async () => {
            await api.logOut();
            restart();
          }) },
          "Log out",
        ),
      ),
    ),
    current ? board(current, tickets) : welcome(),
  );
}

function projectPicker(projects: Project[], current: Project): HTMLElement {
  const names = Object.fromEntries(projects.map((p) => [p.id, p.name]));
  const picker = select("project", names, String(current.id));
  picker.setAttribute("aria-label", "Project");
  picker.addEventListener("change", () => openProject(Number(picker.value)));
  return el(
    "div", { className: "picker" },
    picker,
    el("button", { type: "button", onclick: () => editProject(current) }, "Rename"),
    el("button", { type: "button", onclick: () => editProject() }, "New project"),
  );
}

/** The project's number is kept in the address, so a refresh stays on it. */
function openProject(id: number): void {
  history.replaceState(null, "", `#${id}`);
  void run(showApp);
}

function welcome(): HTMLElement {
  return el(
    "main", { className: "welcome" },
    el("h2", {}, "Start with a project"),
    el("p", {}, "A project is one piece of software. Its tickets are the bugs, tasks and to-dos for it."),
    el(
      "button", { type: "button", className: "primary", onclick: () => editProject() },
      "New project",
    ),
  );
}

function board(project: Project, tickets: Ticket[]): HTMLElement {
  return el(
    "main", {},
    el(
      "div", { className: "title-row" },
      el("h2", {}, project.name),
      el(
        "button",
        { type: "button", className: "primary", onclick: () => editTicket(project) },
        "New ticket",
      ),
    ),
    el(
      "div", { className: "board" },
      ...COLUMNS.map(({ title, empty, statuses }) => {
        const found = tickets.filter((t) => statuses.includes(t.status));
        return el(
          "section", { className: title === "Needs you" && found.length ? "column yours" : "column" },
          el("h3", {}, title, el("span", { className: "count" }, String(found.length))),
          ...(found.length
            ? found.map((t) => card(project, t))
            : [el("p", { className: "empty" }, empty)]),
        );
      }),
    ),
  );
}

function card(project: Project, ticket: Ticket): HTMLElement {
  return el(
    "button",
    { type: "button", className: "tag card", onclick: () => editTicket(project, ticket) },
    el("span", { className: "meta" }, `${TYPES[ticket.type]} ${ticket.id}`),
    el("strong", {}, ticket.title),
    el("span", { className: `status ${ticket.status}` }, STATUSES[ticket.status]),
  );
}

// --- Pop-up forms ---

function cancelButton(close: () => void): HTMLButtonElement {
  return el("button", { type: "button", onclick: close }, "Cancel");
}

function editProject(project?: Project): void {
  openDialog(project ? "Rename project" : "New project", (close) => [
    form(
      project ? "Save" : "Create project",
      [field("Name", el("input", {
        name: "name", required: true, maxLength: 100, value: project?.name ?? "",
      }))],
      async ({ name }) => {
        const saved = project
          ? await api.renameProject(project.id, name!)
          : await api.createProject(name!);
        close();
        openProject(saved.id);
      },
      cancelButton(close),
    ),
  ]);
}

function editTicket(project: Project, ticket?: Ticket): void {
  openDialog(ticket ? `${TYPES[ticket.type]} ${ticket.id}` : "New ticket", (close) => [
    form(
      ticket ? "Save" : "Create ticket",
      [
        field("Title", el("input", {
          name: "title", required: true, maxLength: 200, value: ticket?.title ?? "",
        })),
        field(
          "Description",
          el("textarea", {
            name: "description", rows: 8, maxLength: 20000, value: ticket?.description ?? "",
          }),
          "What happens, what should happen, and how to make it happen again.",
        ),
        el(
          "div", { className: "pair" },
          field("Type", select("type", TYPES, ticket?.type ?? "bug")),
          ...(ticket ? [field("Status", select("status", STATUSES, ticket.status))] : []),
        ),
      ],
      async (values) => {
        await (ticket ? api.updateTicket(ticket.id, values) : api.createTicket(project.id, values));
        close();
        await run(showApp);
      },
      cancelButton(close),
    ),
  ]);
}

// --- Start ---

/** Runs something that talks to the server, and deals with it going wrong. */
async function run(action: () => Promise<void>): Promise<void> {
  try {
    await action();
  } catch (error) {
    if (error instanceof api.ApiError && error.status === 401) return restart();
    app.prepend(el("p", { className: "errors banner" }, String((error as Error).message)));
  }
}

void run(async () => {
  const { email } = await api.getMe();
  if (email) await showApp();
  else showLogin();
});
