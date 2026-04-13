type MarkdownViewerProps = {
  content: string;
};

export function MarkdownViewer({ content }: MarkdownViewerProps) {
  const blocks = content.split(/\n\s*\n/).map((block) => block.trim()).filter(Boolean);

  return (
    <article className="task-panel" style={{ minHeight: "100%" }}>
      <div className="task-panel__header">
        <span className="task-panel__eyebrow">MARKDOWN</span>
        <h3>Markdown Render</h3>
      </div>
      <div className="task-form-grid">
        {blocks.map((block, index) => {
          if (block.startsWith("# ")) {
            return <h1 key={`${block}-${index}`}>{block.slice(2)}</h1>;
          }
          if (block.startsWith("## ")) {
            return <h2 key={`${block}-${index}`}>{block.slice(3)}</h2>;
          }
          return <p key={`${block}-${index}`}>{block}</p>;
        })}
      </div>
    </article>
  );
}
