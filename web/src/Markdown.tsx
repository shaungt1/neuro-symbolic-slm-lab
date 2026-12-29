import { isValidElement, memo, type ReactNode } from "react"
import ReactMarkdown from "react-markdown"
import remarkGfm from "remark-gfm"
import { CopyButton } from "./parts"

const words = (n: ReactNode): string =>
  typeof n === "string" || typeof n === "number" ? String(n) : Array.isArray(n) ? n.map(words).join("") : isValidElement<{ children?: ReactNode }>(n) ? words(n.props.children) : ""

/* HTML inside the text is shown as text, and pictures from other websites are never fetched. */
export const Markdown = memo(function Markdown({ text }: { text: string }) {
  return <div className="md"><ReactMarkdown remarkPlugins={[remarkGfm]} components={{
    a: ({ href, children }) => <a href={href} target="_blank" rel="noreferrer noopener">{children}</a>,
    img: ({ alt, src }) => <span className="muted">[Picture: {alt || String(src ?? "")}]</span>,
    table: ({ children }) => <div className="table"><table>{children}</table></div>,
    pre: ({ children }) => {
      const kind = isValidElement<{ className?: string }>(children) ? /language-([\w+-]+)/.exec(children.props.className ?? "")?.[1] : ""
      return <div className="codeBlock"><div className="row spread"><small>{kind || "text"}</small><CopyButton size="xs" text={words(children).replace(/\n$/, "")} /></div><pre>{children}</pre></div>
    },
  }}>{text}</ReactMarkdown></div>
})
