import type { ReactNode } from "react"
import clsx from "clsx"

interface ChartEntryProps {
  label: string
  timestamp?: string
  accentClassName: string
  children: ReactNode
}

export function ChartEntry({ label, timestamp, accentClassName, children }: ChartEntryProps) {
  return (
    <div className={clsx("border-l-2 pl-4", accentClassName)}>
      <div className="mb-1.5 flex items-baseline justify-between gap-3">
        <p className="font-mono text-xs font-semibold uppercase tracking-wide text-ink-muted">
          {label}
        </p>
        {timestamp && (
          <p className="font-mono text-xs text-ink-muted">
            {new Date(timestamp).toLocaleTimeString()}
          </p>
        )}
      </div>
      <div className="text-sm text-ink">{children}</div>
    </div>
  )
}

interface FieldProps {
  label: string
  children: ReactNode
}

export function Field({ label, children }: FieldProps) {
  return (
    <div className="mb-2 last:mb-0">
      <span className="mr-2 font-mono text-xs uppercase tracking-wide text-ink-muted">
        {label}
      </span>
      <span>{children}</span>
    </div>
  )
}
