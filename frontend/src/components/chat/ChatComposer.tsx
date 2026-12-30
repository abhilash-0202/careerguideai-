import React, { useState, useRef, KeyboardEvent } from 'react';
import { Send, Paperclip, FileText, Sparkles, X, Upload } from 'lucide-react';

interface ChatComposerProps {
  onSendMessage: (content: string) => void;
  onUploadResumeFile: (file: File) => void;
  disabled?: boolean;
  isUploading?: boolean;
}

export const ChatComposer: React.FC<ChatComposerProps> = ({
  onSendMessage,
  onUploadResumeFile,
  disabled = false,
  isUploading = false,
}) => {
  const [text, setText] = useState('');
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [showAttachmentMenu, setShowAttachmentMenu] = useState(false);
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const file = e.target.files[0];
      setSelectedFile(file);
      setShowAttachmentMenu(false);
    }
  };

  const handleRemoveFile = () => {
    setSelectedFile(null);
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };

  const handleSubmit = (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (disabled || isUploading) return;

    if (selectedFile) {
      onUploadResumeFile(selectedFile);
      setSelectedFile(null);
      if (fileInputRef.current) fileInputRef.current.value = '';
      return;
    }

    if (!text.trim()) return;
    onSendMessage(text.trim());
    setText('');
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
    }
  };

  const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  const handleTextChange = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    setText(e.target.value);
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 160)}px`;
    }
  };

  return (
    <div className="p-4 bg-brand-surface border-t border-brand-border shrink-0">
      {/* Hidden file input for resume attachment */}
      <input
        type="file"
        ref={fileInputRef}
        onChange={handleFileSelect}
        accept=".pdf,.docx"
        className="hidden"
      />

      <div className="max-w-3xl mx-auto relative">
        {/* Attachment menu popover */}
        {showAttachmentMenu && (
          <div className="absolute bottom-full mb-2 left-0 bg-brand-surface border border-brand-border rounded-xl shadow-card p-2 w-60 z-30">
            <div className="text-[11px] font-semibold text-brand-text-secondary uppercase px-2 py-1">
              Add Resume Context
            </div>
            <button
              type="button"
              onClick={() => {
                setShowAttachmentMenu(false);
                fileInputRef.current?.click();
              }}
              className="w-full flex items-center space-x-2.5 px-2.5 py-2 text-xs text-brand-text-primary hover:bg-brand-hover rounded-lg transition-colors text-left font-medium"
            >
              <FileText className="w-4 h-4 text-brand-accent" />
              <div>
                <div>Upload Resume (PDF / DOCX)</div>
                <div className="text-[10px] text-brand-text-secondary">Rule-based profile & skill extraction</div>
              </div>
            </button>
          </div>
        )}

        {/* Selected file pill */}
        {selectedFile && (
          <div className="mb-2 inline-flex items-center gap-2 px-3 py-1.5 rounded-lg bg-[#315C4A]/10 border border-[#315C4A]/20 text-xs font-medium text-[#1E2923]">
            <FileText className="w-4 h-4 text-[#315C4A]" />
            <span className="truncate max-w-xs">{selectedFile.name}</span>
            <span className="text-[10px] text-[#526B5C]">({(selectedFile.size / 1024).toFixed(1)} KB)</span>
            <button
              type="button"
              onClick={handleRemoveFile}
              className="p-0.5 rounded hover:bg-[#315C4A]/20 text-[#526B5C] hover:text-[#1E2923]"
              title="Remove file"
            >
              <X className="w-3.5 h-3.5" />
            </button>
          </div>
        )}

        <form onSubmit={handleSubmit} className="relative flex items-end gap-2 bg-brand-bg border border-brand-border rounded-xl p-2 focus-within:border-brand-accent transition-colors">
          {/* Paperclip Button */}
          <button
            type="button"
            onClick={() => setShowAttachmentMenu(!showAttachmentMenu)}
            className="p-2 rounded-lg text-brand-text-secondary hover:text-brand-text-primary hover:bg-brand-hover transition-colors"
            title="Attach background context or resume"
          >
            <Paperclip className="w-5 h-5" />
          </button>

          {/* Text Area */}
          <textarea
            ref={textareaRef}
            value={text}
            onChange={handleTextChange}
            onKeyDown={handleKeyDown}
            placeholder={selectedFile ? `Click send to analyze '${selectedFile.name}'...` : "Ask about careers, skill health, roadmaps, or guidance..."}
            rows={1}
            disabled={disabled || isUploading}
            className="flex-1 bg-transparent border-none outline-none resize-none text-sm text-brand-text-primary placeholder:text-brand-text-secondary py-1.5 max-h-40 overflow-y-auto"
          />

          {/* Submit / Upload Button */}
          <button
            type="submit"
            disabled={(!text.trim() && !selectedFile) || disabled || isUploading}
            className="p-2 rounded-lg bg-brand-accent text-white hover:bg-brand-accent-hover disabled:opacity-40 disabled:hover:bg-brand-accent transition-colors shrink-0 flex items-center justify-center"
            title={selectedFile ? "Upload and Extract Resume" : "Send Message"}
          >
            {isUploading ? (
              <Upload className="w-4 h-4 animate-bounce" />
            ) : (
              <Send className="w-4 h-4" />
            )}
          </button>
        </form>

        <div className="mt-2 flex items-center justify-between text-[11px] text-brand-text-secondary px-1">
          <span>Press Enter to send, Shift + Enter for newline</span>
          <span className="flex items-center space-x-1">
            <Sparkles className="w-3 h-3 text-brand-accent" />
            <span>CareerGuide Agent Shell</span>
          </span>
        </div>
      </div>
    </div>
  );
};
