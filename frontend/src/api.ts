// Everything the page says to the server goes through this file.

export type TicketType = "bug" | "task" | "todo";

export type Status =
  | "suggested" | "new" | "analysing" | "fixing" | "waiting"
  | "approved" | "merged" | "needs_you" | "rejected" | "dismissed";

export interface Project {
  id: number;
  name: string;
}

export interface Ticket {
  id: number;
  title: string;
  description: string;
  type: TicketType;
  status: Status;
  created: string;
  updated: string;
}

/** An answer from the server that means "no", with the reasons to show. */
export class ApiError extends Error {
  constructor(readonly status: number, readonly reasons: string[]) {
    super(reasons.join(" "));
  }
}

function csrfToken(): string {
  return document.cookie.match(/(?:^|; )csrftoken=([^;]+)/)?.[1] ?? "";
}

async function send<T>(method: string, path: string, data?: object): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`/api/${path}`, {
      method,
      headers: { "Content-Type": "application/json", "X-CSRFToken": csrfToken() },
      body: data ? JSON.stringify(data) : undefined,
    });
  } catch {
    throw new ApiError(0, ["Can't reach the server. Is it still running?"]);
  }
  const body = await response.json().catch(() => null);
  if (response.ok) return body as T;

  const errors = body?.errors as Record<string, string[]> | undefined;
  throw new ApiError(
    response.status,
    errors
      ? Object.entries(errors).flatMap(([field, reasons]) => reasons.map((r) => `${field}: ${r}`))
      : [body?.error ?? `The server couldn't do that (error ${response.status}).`],
  );
}

type Me = { email: string | null };

export const getMe = () => send<Me>("GET", "me");
export const signUp = (email: string, password: string) =>
  send<Me>("POST", "signup", { email, password });
export const logIn = (email: string, password: string) =>
  send<Me>("POST", "login", { email, password });
export const logOut = () => send("POST", "logout");

export const getProjects = async () =>
  (await send<{ projects: Project[] }>("GET", "projects")).projects;
export const createProject = (name: string) => send<Project>("POST", "projects", { name });
export const renameProject = (id: number, name: string) =>
  send<Project>("PATCH", `projects/${id}`, { name });

export type TicketDraft = Partial<Pick<Ticket, "title" | "description" | "type" | "status">>;

export const getTickets = async (projectId: number) =>
  (await send<{ tickets: Ticket[] }>("GET", `projects/${projectId}/tickets`)).tickets;
export const createTicket = (projectId: number, draft: TicketDraft) =>
  send<Ticket>("POST", `projects/${projectId}/tickets`, draft);
export const updateTicket = (id: number, draft: TicketDraft) =>
  send<Ticket>("PATCH", `tickets/${id}`, draft);
