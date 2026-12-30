import React, { useEffect, useRef } from 'react';
import { User, Bot, Sparkles } from 'lucide-react';
import { Message } from '../../types';
import { MarkdownContent } from './MarkdownContent';

interface MessageListProps {
  messages: Message[];
  isLoading?: boolean;
}

export const MessageList: React.FC<MessageListProps> = ({ messages, isLoading }) => {
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isLoading]);

  return (
    <div className="flex-1 overflow-y-auto px-4 py-6 space-y-6">
      {messages.map((message) => {
        const isUser = message.role === 'user';
        return (
          <div
            key={message.id}
            className={`flex items-start gap-3 max-w-3xl mx-auto ${
              isUser ? 'flex-row-reverse' : 'flex-row'
            }`}
          >
            {/* Avatar */}
            <div
              className={`w-8 h-8 rounded-lg flex items-center justify-center shrink-0 font-medium text-xs shadow-subtle ${
                isUser
                  ? 'bg-brand-accent text-white'
                  : 'bg-brand-accent-light text-brand-accent border border-brand-accent/20'
              }`}
            >
              {isUser ? <User className="w-4 h-4" /> : <Bot className="w-4 h-4" />}
            </div>

            {/* Message Bubble */}
            <div
              className={`flex flex-col space-y-1 max-w-[85%] sm:max-w-[80%] ${
                isUser ? 'items-end' : 'items-start'
              }`}
            >
              <div className="flex items-center space-x-2 text-[11px] text-brand-text-secondary px-1">
                <span className="font-medium">
                  {isUser ? 'You' : 'CareerGuide AI'}
                </span>
                <span>•</span>
                <span>{message.timestamp}</span>
              </div>

              <div
                className={`p-4 rounded-xl text-sm leading-relaxed ${
                  isUser
                    ? 'bg-brand-accent text-white rounded-tr-none whitespace-pre-wrap'
                    : 'bg-brand-surface text-brand-text-primary border border-brand-border shadow-subtle rounded-tl-none overflow-hidden'
                }`}
              >
                {isUser ? (
                  message.content
                ) : (
                  <MarkdownContent content={message.content} />
                )}
              </div>
            </div>
          </div>
        );
      })}

      {/* Loading Indicator */}
      {isLoading && (
        <div className="flex items-start gap-3 max-w-3xl mx-auto">
          <div className="w-8 h-8 rounded-lg bg-brand-accent-light text-brand-accent flex items-center justify-center shrink-0 shadow-subtle border border-brand-accent/20">
            <Sparkles className="w-4 h-4 animate-spin" />
          </div>
          <div className="bg-brand-surface border border-brand-border p-4 rounded-xl rounded-tl-none shadow-subtle flex items-center space-x-2">
            <div className="w-2 h-2 rounded-full bg-brand-accent animate-bounce" style={{ animationDelay: '0ms' }}></div>
            <div className="w-2 h-2 rounded-full bg-brand-accent animate-bounce" style={{ animationDelay: '150ms' }}></div>
            <div className="w-2 h-2 rounded-full bg-brand-accent animate-bounce" style={{ animationDelay: '300ms' }}></div>
          </div>
        </div>
      )}

      <div ref={bottomRef} />
    </div>
  );
};
