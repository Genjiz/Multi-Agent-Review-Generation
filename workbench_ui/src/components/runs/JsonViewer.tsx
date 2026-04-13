type JsonViewerProps = {
  value: unknown;
};

export function JsonViewer({ value }: JsonViewerProps) {
  return <pre className="task-command-preview">{JSON.stringify(value, null, 2)}</pre>;
}
