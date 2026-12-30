import React from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { ExternalLink } from 'lucide-react';

interface MarkdownContentProps {
  content: string;
}

export const MarkdownContent: React.FC<MarkdownContentProps> = ({ content }) => {
  return (
    <ReactMarkdown
      remarkPlugins={[remarkGfm]}
      components={{
        h1: ({ children }) => (
          <h1 className="text-base sm:text-lg font-bold text-brand-text-primary mt-4 mb-2 pb-1 border-b border-brand-border flex items-center gap-2">
            {children}
          </h1>
        ),
        h2: ({ children }) => (
          <h2 className="text-sm sm:text-base font-bold text-brand-text-primary mt-3.5 mb-2 flex items-center gap-1.5">
            {children}
          </h2>
        ),
        h3: ({ children }) => (
          <h3 className="text-xs sm:text-sm font-semibold text-brand-text-primary mt-2.5 mb-1.5">
            {children}
          </h3>
        ),
        p: ({ children }) => (
          <p className="mb-2.5 last:mb-0 leading-relaxed text-sm text-brand-text-primary">
            {children}
          </p>
        ),
        strong: ({ children }) => (
          <strong className="font-semibold text-brand-text-primary">
            {children}
          </strong>
        ),
        em: ({ children }) => (
          <em className="italic text-brand-text-secondary">
            {children}
          </em>
        ),
        ul: ({ children }) => (
          <ul className="list-disc pl-5 my-2.5 space-y-1.5 text-sm text-brand-text-primary">
            {children}
          </ul>
        ),
        ol: ({ children }) => (
          <ol className="list-decimal pl-5 my-2.5 space-y-1.5 text-sm text-brand-text-primary">
            {children}
          </ol>
        ),
        li: ({ children }) => (
          <li className="leading-relaxed text-sm pl-1">
            {children}
          </li>
        ),
        blockquote: ({ children }) => (
          <blockquote className="border-l-4 border-brand-accent pl-3.5 my-3 text-brand-text-secondary italic bg-brand-accent-light/30 py-2 rounded-r-md">
            {children}
          </blockquote>
        ),
        hr: () => (
          <hr className="my-4 border-t border-brand-border" />
        ),
        table: ({ children }) => (
          <div className="my-3 overflow-x-auto rounded-lg border border-brand-border bg-brand-surface shadow-sm">
            <table className="min-w-full divide-y divide-brand-border text-left text-xs sm:text-sm">
              {children}
            </table>
          </div>
        ),
        thead: ({ children }) => (
          <thead className="bg-brand-bg-alt/90 font-semibold text-brand-text-primary border-b border-brand-border">
            {children}
          </thead>
        ),
        tbody: ({ children }) => (
          <tbody className="divide-y divide-brand-border bg-brand-surface/60">
            {children}
          </tbody>
        ),
        tr: ({ children }) => (
          <tr className="hover:bg-brand-bg/60 transition-colors">
            {children}
          </tr>
        ),
        th: ({ children }) => (
          <th className="px-3.5 py-2 font-semibold text-brand-text-primary text-xs uppercase tracking-wider">
            {children}
          </th>
        ),
        td: ({ children }) => (
          <td className="px-3.5 py-2 text-brand-text-secondary whitespace-normal text-xs sm:text-sm">
            {children}
          </td>
        ),
        code: ({ className, children, ...props }) => {
          const isInline = !className && !String(children).includes('\n');
          if (isInline) {
            return (
              <code
                className="px-1.5 py-0.5 rounded bg-brand-bg text-brand-accent text-xs font-mono border border-brand-border"
                {...props}
              >
                {children}
              </code>
            );
          }
          return (
            <code className="text-xs font-mono text-brand-text-primary" {...props}>
              {children}
            </code>
          );
        },
        pre: ({ children }) => (
          <pre className="my-3 p-3.5 rounded-lg bg-brand-bg border border-brand-border overflow-x-auto text-xs font-mono text-brand-text-primary">
            {children}
          </pre>
        ),
        a: ({ href, children }) => (
          <a
            href={href}
            target="_blank"
            rel="noopener noreferrer"
            className="text-brand-accent hover:underline font-medium inline-flex items-center gap-1 mx-0.5"
          >
            <span>{children}</span>
            <ExternalLink className="w-3 h-3 inline-block opacity-75" />
          </a>
        ),
      }}
    >
      {content}
    </ReactMarkdown>
  );
};
