import { useState } from "react"
import { Check, Copy } from "lucide-react"
import { useTheme } from "next-themes"

import { Prism as SyntaxHighlighter } from "react-syntax-highlighter"

import {
  oneDark,
  oneLight
} from "react-syntax-highlighter/dist/esm/styles/prism"

import { toast } from "sonner"

import { Button } from "@/components/ui/button"


interface CodeBlockProps {

  language: string
  code: string

}


export function CodeBlock({
  language,
  code
}: CodeBlockProps) {

  const [copied, setCopied] = useState(false)

  const { resolvedTheme } = useTheme()


  async function handleCopy() {

    try {

      await navigator.clipboard.writeText(code)

      setCopied(true)

      toast.success("Code copied to clipboard.")

    } catch {

      toast.error("Unable to copy code.")

    }

  }


  return (

    <div className="my-4 min-w-0 overflow-hidden rounded-xl border bg-muted/30">

      {/* Code block header */}

      <div className="flex items-center justify-between border-b bg-muted/50 px-4 py-2">

        <span className="text-xs font-medium text-muted-foreground">

          {language || "text"}

        </span>

        <Button

          variant="ghost"

          size="sm"

          className="h-7 gap-2 text-xs"

          onClick={handleCopy}

        >

          {copied

            ? <Check className="size-3.5" />

            : <Copy className="size-3.5" />

          }

          {copied ? "Copied" : "Copy code"}

        </Button>

      </div>


      {/* Syntax-highlighted code */}

      <SyntaxHighlighter

        language={language || "text"}

        style={
          resolvedTheme === "dark"
            ? oneDark
            : oneLight
        }

        customStyle={{
          margin: 0,
          padding: "1rem",
          background: "transparent",
          fontSize: "0.8rem",
          lineHeight: "1.7",
          borderRadius: 0
        }}

        codeTagProps={{
          style: {
            fontFamily: "monospace",
            background: "transparent"
          }
        }}

        showLineNumbers={code.split("\n").length > 5}

        wrapLongLines={false}

      >

        {code}

      </SyntaxHighlighter>

    </div>

  )

}