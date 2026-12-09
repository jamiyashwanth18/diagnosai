import type { SlotTheme } from "./types";

export const slotTheme: SlotTheme = {
  AuthForm: {
    error: "text-xs text-red-600",
    field: "flex flex-col gap-2",
    form: "flex flex-col gap-5 text-left",
    input:
      "h-11 w-full px-3 bg-[var(--brand-bg)] border border-[var(--brand-border)] rounded-none text-sm text-[var(--brand-fg)] placeholder:text-[var(--brand-fg-muted)] hover:border-[var(--brand-accent)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--brand-primary)]",
    label:
      "text-xs uppercase tracking-[0.2em] text-[var(--brand-fg-muted)] font-[family-name:var(--brand-font-heading)]",
    link: "mt-6 inline-block text-xs uppercase tracking-[0.2em] text-[var(--brand-fg-muted)] underline underline-offset-4 hover:text-[var(--brand-primary)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--brand-primary)]",
    notice: "mt-4 text-xs tracking-[0.1em] text-[var(--brand-fg-muted)]",
    root: "w-full max-w-md mx-auto my-12 p-10 bg-[var(--brand-surface)] border border-[var(--brand-accent)] outline outline-1 outline-offset-4 outline-[var(--brand-primary)] text-center font-[family-name:var(--brand-font-body)] text-[var(--brand-fg)]",
    sso: "mt-8 pt-6 border-t border-[var(--brand-accent)] flex flex-col gap-3",
    ssoButton:
      "h-11 w-full bg-[var(--brand-surface)] border border-[var(--brand-border)] text-xs uppercase tracking-[0.2em] text-[var(--brand-fg)] hover:bg-[var(--brand-hover)] hover:border-[var(--brand-accent)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--brand-primary)]",
    submit:
      "h-11 w-full bg-[var(--brand-primary)] text-[var(--brand-accent)] text-xs uppercase tracking-[0.25em] border border-[var(--brand-primary)] font-[family-name:var(--brand-font-heading)] hover:bg-[var(--brand-neutral)] hover:text-[var(--brand-bg)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--brand-primary)]",
    title:
      "mb-8 text-2xl uppercase tracking-[0.3em] text-[var(--brand-primary)] font-[family-name:var(--brand-font-heading)]",
  },
  DataForm: {
    actions:
      "flex items-center justify-center gap-4 pt-6 mt-2 border-t border-[var(--brand-accent)]",
    checkbox:
      "h-4 w-4 rounded-none border border-[var(--brand-border)] bg-[var(--brand-bg)] accent-[var(--brand-primary)] hover:border-[var(--brand-accent)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--brand-primary)]",
    error: "text-xs text-red-600",
    field: "flex flex-col gap-2",
    input:
      "h-11 w-full px-3 bg-[var(--brand-bg)] border border-[var(--brand-border)] rounded-none text-sm text-[var(--brand-fg)] placeholder:text-[var(--brand-fg-muted)] hover:border-[var(--brand-accent)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--brand-primary)]",
    label:
      "text-xs uppercase tracking-[0.2em] text-[var(--brand-fg-muted)] font-[family-name:var(--brand-font-heading)]",
    notice: "text-xs tracking-[0.1em] text-[var(--brand-fg-muted)] text-center",
    root: "w-full max-w-2xl mx-auto p-8 bg-[var(--brand-surface)] border border-[var(--brand-accent)] outline outline-1 outline-offset-4 outline-[var(--brand-primary)] flex flex-col gap-6 font-[family-name:var(--brand-font-body)] text-[var(--brand-fg)]",
    select:
      "h-11 w-full px-3 bg-[var(--brand-bg)] border border-[var(--brand-border)] rounded-none text-sm text-[var(--brand-fg)] hover:border-[var(--brand-accent)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--brand-primary)]",
    submit:
      "h-11 px-10 bg-[var(--brand-primary)] text-[var(--brand-accent)] text-xs uppercase tracking-[0.25em] border border-[var(--brand-primary)] font-[family-name:var(--brand-font-heading)] hover:bg-[var(--brand-neutral)] hover:text-[var(--brand-bg)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--brand-primary)]",
    textarea:
      "w-full min-h-28 p-3 bg-[var(--brand-bg)] border border-[var(--brand-border)] rounded-none text-sm text-[var(--brand-fg)] placeholder:text-[var(--brand-fg-muted)] hover:border-[var(--brand-accent)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--brand-primary)]",
  },
  DataList: {
    action:
      "h-9 px-4 border border-[var(--brand-border)] bg-[var(--brand-surface)] text-xs uppercase tracking-[0.2em] text-[var(--brand-fg)] hover:bg-[var(--brand-hover)] hover:border-[var(--brand-accent)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--brand-primary)]",
    badge:
      "inline-flex items-center px-2 py-1 border border-[var(--brand-accent)] rounded-none text-[10px] uppercase tracking-[0.2em] text-[var(--brand-primary)]",
    empty:
      "py-16 text-center text-sm uppercase tracking-[0.2em] text-[var(--brand-fg-muted)] font-[family-name:var(--brand-font-heading)]",
    error: "py-8 text-center text-sm text-red-600",
    image: "h-14 w-14 object-cover rounded-none border border-[var(--brand-accent)]",
    item: "flex items-center gap-4 px-2 py-4 hover:bg-[var(--brand-hover)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-[-2px] focus-visible:outline-[var(--brand-primary)]",
    itemMeta: "ml-auto text-xs tabular-nums text-[var(--brand-fg-muted)]",
    itemSubtitle: "text-xs text-[var(--brand-fg-muted)]",
    itemTitle:
      "text-sm uppercase tracking-[0.2em] text-[var(--brand-primary)] font-[family-name:var(--brand-font-heading)]",
    list: "flex flex-col divide-y divide-[var(--brand-border)]",
    root: "w-full p-6 bg-[var(--brand-surface)] border border-[var(--brand-accent)] outline outline-1 outline-offset-4 outline-[var(--brand-primary)] font-[family-name:var(--brand-font-body)] text-[var(--brand-fg)]",
    search:
      "h-10 w-full max-w-sm mx-auto mb-6 block px-3 bg-[var(--brand-bg)] border border-[var(--brand-border)] rounded-none text-sm text-[var(--brand-fg)] placeholder:text-[var(--brand-fg-muted)] hover:border-[var(--brand-accent)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--brand-primary)]",
    skeleton: "h-14 w-full my-2 bg-[var(--brand-hover)] animate-pulse",
  },
  DataTable: {
    cell: "px-4 py-3 align-middle text-[var(--brand-fg)] tabular-nums",
    empty:
      "py-16 text-center text-sm uppercase tracking-[0.2em] text-[var(--brand-fg-muted)] font-[family-name:var(--brand-font-heading)]",
    error: "py-8 text-center text-sm text-red-600",
    filter:
      "h-10 px-3 bg-[var(--brand-bg)] border border-[var(--brand-border)] rounded-none text-sm text-[var(--brand-fg)] hover:border-[var(--brand-accent)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--brand-primary)]",
    head: "border-b border-[var(--brand-accent)]",
    headCell:
      "px-4 py-3 text-left text-xs uppercase tracking-[0.2em] text-[var(--brand-fg-muted)] font-[family-name:var(--brand-font-heading)]",
    pageButton:
      "h-9 min-w-9 px-3 border border-[var(--brand-border)] bg-[var(--brand-surface)] text-xs uppercase tracking-[0.15em] text-[var(--brand-fg)] tabular-nums hover:bg-[var(--brand-hover)] hover:border-[var(--brand-accent)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--brand-primary)]",
    pagination:
      "flex items-center justify-center gap-2 pt-4 mt-4 border-t border-[var(--brand-accent)]",
    root: "w-full bg-[var(--brand-surface)] border border-[var(--brand-accent)] outline outline-1 outline-offset-4 outline-[var(--brand-primary)] p-6 font-[family-name:var(--brand-font-body)] text-[var(--brand-fg)]",
    row: "border-b border-[var(--brand-border)] hover:bg-[var(--brand-hover)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-[-2px] focus-visible:outline-[var(--brand-primary)]",
    search:
      "h-10 w-full max-w-xs px-3 bg-[var(--brand-bg)] border border-[var(--brand-border)] rounded-none text-sm text-[var(--brand-fg)] placeholder:text-[var(--brand-fg-muted)] hover:border-[var(--brand-accent)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--brand-primary)]",
    skeleton: "h-4 w-full my-3 bg-[var(--brand-hover)] animate-pulse",
    table: "w-full border-collapse text-sm tabular-nums",
    toolbar:
      "flex flex-wrap items-center justify-between gap-4 pb-4 mb-4 border-b border-[var(--brand-accent)]",
  },
};
