import React from 'react';
import Editor from '@monaco-editor/react';

const MONACO_LANG_MAP = {
  Python: 'python',
  JavaScript: 'javascript',
  Java: 'java',
  C: 'c',
  'C++': 'cpp',
  SQL: 'sql',
};

export default function CodingEditor({ language, value, onChange, height = '400px' }) {
  return (
    <div className="rounded-xl overflow-hidden border border-slate-300 bg-slate-950">
      <Editor
        height={height}
        language={MONACO_LANG_MAP[language] || 'python'}
        theme="vs-dark"
        value={value}
        onChange={(val) => onChange(val ?? '')}
        options={{
          minimap: { enabled: false },
          fontSize: 14,
          lineNumbers: 'on',
          scrollBeyondLastLine: false,
          automaticLayout: true,
          tabSize: 4,
          wordWrap: 'on',
        }}
      />
    </div>
  );
}
