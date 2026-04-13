type ArtifactTreeNode = {
  name: string;
  path: string;
  is_dir: boolean;
  children: ArtifactTreeNode[];
};

type ArtifactTreeProps = {
  node: ArtifactTreeNode | null;
  selectedPath: string | null;
  onSelect: (path: string) => void;
};

type TreeBranchProps = {
  node: ArtifactTreeNode;
  selectedPath: string | null;
  onSelect: (path: string) => void;
};

function TreeBranch({ node, selectedPath, onSelect }: TreeBranchProps) {
  if (!node.is_dir) {
    return (
      <button
        className={node.path === selectedPath ? "task-catalog-item is-active" : "task-catalog-item"}
        onClick={() => onSelect(node.path)}
        style={{ marginLeft: "1rem" }}
        type="button"
      >
        <strong>{node.name}</strong>
        <p>{node.path}</p>
      </button>
    );
  }

  return (
    <details open style={{ marginLeft: "0.5rem" }}>
      <summary style={{ cursor: "pointer", margin: "0.35rem 0" }}>{node.name}</summary>
      <div className="task-form-grid">
        {node.children.map((child) => (
          <TreeBranch key={child.path} node={child} onSelect={onSelect} selectedPath={selectedPath} />
        ))}
      </div>
    </details>
  );
}

export function ArtifactTree({ node, selectedPath, onSelect }: ArtifactTreeProps) {
  return (
    <section className="task-panel">
      <div className="task-panel__header">
        <span className="task-panel__eyebrow">ARTIFACT TREE</span>
        <h3>产物目录</h3>
      </div>
      {!node ? (
        <p className="task-empty">等待 run 详情加载...</p>
      ) : (
        <TreeBranch node={node} onSelect={onSelect} selectedPath={selectedPath} />
      )}
    </section>
  );
}
