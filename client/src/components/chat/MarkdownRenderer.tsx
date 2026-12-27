import { lazy, Suspense } from "react"

import Markdown from "react-markdown"
import remarkGfm from "remark-gfm"


// Lazy-load syntax highlighting

const CodeBlock = lazy(() =>
  import("@/components/chat/CodeBlock")
    .then((module) => ({
      default: module.CodeBlock
    }))
)


interface MarkdownRendererProps {

  content: string

}


export function MarkdownRenderer({
  content
}: MarkdownRendererProps) {

  return (

    <div className="min-w-0 wrap-break-word text-sm leading-7">

      <Markdown

        remarkPlugins={[remarkGfm]}

        skipHtml

        components={{

          // Headings

          h1: ({ children }) => (

            <h1 className="mb-3 mt-6 text-2xl font-bold tracking-tight">

              {children}

            </h1>

          ),

          h2: ({ children }) => (

            <h2 className="mb-3 mt-5 text-xl font-semibold tracking-tight">

              {children}

            </h2>

          ),

          h3: ({ children }) => (

            <h3 className="mb-2 mt-4 text-lg font-semibold">

              {children}

            </h3>

          ),

          h4: ({ children }) => (

            <h4 className="mb-2 mt-3 font-semibold">

              {children}

            </h4>

          ),


          // Paragraphs

          p: ({ children }) => (

            <p className="mb-3 leading-7 last:mb-0">

              {children}

            </p>

          ),


          // Lists

          ul: ({ children }) => (

            <ul className="my-3 list-disc space-y-1 pl-6">

              {children}

            </ul>

          ),

          ol: ({ children }) => (

            <ol className="my-3 list-decimal space-y-1 pl-6">

              {children}

            </ol>

          ),

          li: ({ children }) => (

            <li className="pl-1">

              {children}

            </li>

          ),


          // Bold and italic

          strong: ({ children }) => (

            <strong className="font-semibold">

              {children}

            </strong>

          ),

          em: ({ children }) => (

            <em className="italic">

              {children}

            </em>

          ),


          // Blockquote

          blockquote: ({ children }) => (

            <blockquote className="my-4 border-l-2 border-primary/40 pl-4 text-muted-foreground">

              {children}

            </blockquote>

          ),


          // Links

          a: ({ href, children }) => (

            <a

              href={href}

              target="_blank"

              rel="noopener noreferrer"

              className="font-medium text-primary underline underline-offset-4"

            >

              {children}

            </a>

          ),


          // Horizontal divider

          hr: () => (

            <hr className="my-5 border-border" />

          ),


          // Disable external images in responses

          img: ({ alt }) => (

            <span className="text-muted-foreground">

              [Image: {alt || "External image"}]

            </span>

          ),


          // Markdown tables

          table: ({ children }) => (

            <div className="my-4 max-w-full overflow-x-auto rounded-lg border">

              <table className="w-full border-collapse text-sm">

                {children}

              </table>

            </div>

          ),

          thead: ({ children }) => (

            <thead className="bg-muted/60">

              {children}

            </thead>

          ),

          tbody: ({ children }) => (

            <tbody className="divide-y divide-border">

              {children}

            </tbody>

          ),

          tr: ({ children }) => (

            <tr className="border-b last:border-0">

              {children}

            </tr>

          ),

          th: ({ children }) => (

            <th className="whitespace-nowrap px-4 py-3 text-left font-semibold">

              {children}

            </th>

          ),

          td: ({ children }) => (

            <td className="px-4 py-3 align-top">

              {children}

            </td>

          ),


          // Code block wrapper

          pre: ({ children }) => (

            <>{children}</>

          ),


          // Inline and fenced code

          code: ({ className, children, node }) => {

            const match =
              /language-([\w+-]+)/.exec(
                className || ""
              )

            const code =
              String(children).replace(/\n$/, "")

            const isBlock =

              Boolean(match) ||

              String(children).endsWith("\n") ||

              code.includes("\n") ||

              Boolean(
                node?.position &&
                node.position.start.line !==
                  node.position.end.line
              )


            if (isBlock) {

              return (

                <Suspense

                  fallback={

                    <pre className="overflow-x-auto rounded-lg border bg-muted p-4 text-xs">

                      <code>{code}</code>

                    </pre>

                  }

                >

                  <CodeBlock

                    language={match?.[1] || "text"}

                    code={code}

                  />

                </Suspense>

              )

            }


            return (

              <code className="rounded-md bg-muted px-1.5 py-0.5 font-mono text-[0.85em]">

                {children}

              </code>

            )

          }

        }}

      >

        {content}

      </Markdown>

    </div>

  )

}