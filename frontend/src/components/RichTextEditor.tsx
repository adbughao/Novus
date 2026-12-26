import { useEffect, useRef } from "react";

interface Props {
  value: string;
  onChange: (html: string) => void;
  placeholder?: string;
  ariaLabel?: string;
}

const COMMANDS: { label: string; title: string; cmd: string }[] = [
  { label: "B", title: "Bold", cmd: "bold" },
  { label: "I", title: "Italic", cmd: "italic" },
  { label: "• List", title: "Bullet list", cmd: "insertUnorderedList" },
  { label: "1. List", title: "Numbered list", cmd: "insertOrderedList" },
  { label: "⫷", title: "Align left", cmd: "justifyLeft" },
  { label: "≡", title: "Align center", cmd: "justifyCenter" },
  { label: "⫸", title: "Align right", cmd: "justifyRight" },
  { label: "≣", title: "Justify", cmd: "justifyFull" },
];

export function RichTextEditor({
  value,
  onChange,
  placeholder = "Share an idea or update…",
  ariaLabel = "Post editor",
}: Props) {
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (ref.current && ref.current.innerHTML !== value) {
      ref.current.innerHTML = value;
    }
  }, [value]);

  function exec(cmd: string) {
    ref.current?.focus();
    document.execCommand(cmd, false);
    if (ref.current) onChange(ref.current.innerHTML);
  }

  return (
    <div className="rte-wrap">
      <div className="rte-toolbar" role="toolbar" aria-label="Text formatting">
        {COMMANDS.map((c) => (
          <button
            key={c.cmd}
            type="button"
            className="rte-btn"
            title={c.title}
            aria-label={c.title}
            onMouseDown={(e) => {
              e.preventDefault();
              exec(c.cmd);
            }}
          >
            {c.label}
          </button>
        ))}
      </div>
      <div
        ref={ref}
        className="rte-surface"
        contentEditable
        role="textbox"
        aria-multiline="true"
        aria-label={ariaLabel}
        data-placeholder={placeholder}
        onInput={(e) => onChange(e.currentTarget.innerHTML)}
        suppressContentEditableWarning
      />
    </div>
  );
}
