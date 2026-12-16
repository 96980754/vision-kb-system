import { memo, useState } from 'react';
import { useAtom } from 'jotai';
import {
  Code2,
  Download,
  ExternalLink,
  FileDown,
  FileSpreadsheet,
  FileText,
  Image as ImageIcon,
  RefreshCw,
  X,
} from 'lucide-react';
import {
  activeVisionSolutionAtom,
  downloadInlinePreview,
  openInlinePreviewInNewTab,
} from './state';

const VisionSolutionPanel = memo(() => {
  const [solution, setSolution] = useAtom(activeVisionSolutionAtom);
  const [reloadKey, setReloadKey] = useState(0);

  if (!solution) {
    return null;
  }

  const isInline = solution.kind !== 'solution';
  const isSvg = solution.kind === 'svg';

  const subtitle =
    solution.kind === 'solution'
      ? `离线方案书实时预览${solution.generated_at ? ` · ${solution.generated_at}` : ''}`
      : isSvg
        ? 'SVG 矢量图形实时渲染预览'
        : 'HTML 页面实时渲染预览';

  return (
    <div
      className="flex h-full w-full flex-col overflow-hidden border-l border-border-medium bg-surface-primary"
      data-testid="vision-solution-panel"
    >
      <div className="flex shrink-0 items-center justify-between gap-2 border-b border-border-medium bg-surface-secondary/70 px-3 py-2.5">
        <div className="flex min-w-0 items-center gap-2">
          <div className="flex size-7 shrink-0 items-center justify-center rounded-md bg-blue-600/10 text-blue-600 dark:bg-blue-400/15 dark:text-blue-400">
            {solution.kind === 'solution' ? (
              <FileText className="size-4" />
            ) : isSvg ? (
              <ImageIcon className="size-4" />
            ) : (
              <Code2 className="size-4" />
            )}
          </div>
          <div className="min-w-0">
            <h2
              className="truncate text-sm font-semibold text-text-primary"
              title={solution.title}
            >
              {solution.title}
            </h2>
            <p className="truncate text-[11px] text-text-secondary">{subtitle}</p>
          </div>
        </div>

        <div className="flex shrink-0 items-center gap-1.5">
          {!isInline && solution.docx_url && (
            <a
              href={solution.docx_url}
              download
              target="_blank"
              rel="noopener noreferrer"
              title="下载 Word 方案书 (.docx)"
              className="inline-flex items-center gap-1 rounded-md border border-blue-600/30 bg-blue-600/10 px-2 py-1 text-xs font-medium text-blue-700 transition-colors hover:bg-blue-600/20 dark:border-blue-400/30 dark:text-blue-300"
            >
              <FileDown className="size-3.5" />
              <span className="hidden sm:inline">Word</span>
            </a>
          )}

          {!isInline && solution.xlsx_url && (
            <a
              href={solution.xlsx_url}
              download
              target="_blank"
              rel="noopener noreferrer"
              title="下载 Excel BOM 表 (.xlsx)"
              className="inline-flex items-center gap-1 rounded-md border border-emerald-600/30 bg-emerald-600/10 px-2 py-1 text-xs font-medium text-emerald-700 transition-colors hover:bg-emerald-600/20 dark:border-emerald-400/30 dark:text-emerald-300"
            >
              <FileSpreadsheet className="size-3.5" />
              <span className="hidden sm:inline">BOM</span>
            </a>
          )}

          {isInline && (
            <button
              type="button"
              onClick={() => downloadInlinePreview(solution)}
              title={isSvg ? '下载 SVG (.svg)' : '下载 HTML (.html)'}
              className="inline-flex items-center gap-1 rounded-md border border-blue-600/30 bg-blue-600/10 px-2 py-1 text-xs font-medium text-blue-700 transition-colors hover:bg-blue-600/20 dark:border-blue-400/30 dark:text-blue-300"
            >
              <Download className="size-3.5" />
              <span className="hidden sm:inline">{isSvg ? 'SVG' : 'HTML'}</span>
            </button>
          )}

          <button
            type="button"
            onClick={() => setReloadKey((count) => count + 1)}
            title="刷新预览"
            aria-label="刷新预览"
            className="inline-flex size-7 items-center justify-center rounded-md text-text-secondary transition-colors hover:bg-surface-hover hover:text-text-primary"
          >
            <RefreshCw className="size-3.5" />
          </button>

          {!isInline && solution.html_url ? (
            <a
              href={solution.html_url}
              target="_blank"
              rel="noopener noreferrer"
              title="在新窗口中打开 HTML 方案书"
              aria-label="在新窗口中打开 HTML 方案书"
              className="inline-flex size-7 items-center justify-center rounded-md text-text-secondary transition-colors hover:bg-surface-hover hover:text-text-primary"
            >
              <ExternalLink className="size-3.5" />
            </a>
          ) : (
            <button
              type="button"
              onClick={() => openInlinePreviewInNewTab(solution)}
              title="在新窗口中打开预览"
              aria-label="在新窗口中打开预览"
              className="inline-flex size-7 items-center justify-center rounded-md text-text-secondary transition-colors hover:bg-surface-hover hover:text-text-primary"
            >
              <ExternalLink className="size-3.5" />
            </button>
          )}

          <button
            type="button"
            onClick={() => setSolution(null)}
            title="关闭右侧预览栏"
            aria-label="关闭右侧预览栏"
            className="inline-flex size-7 items-center justify-center rounded-md text-text-secondary transition-colors hover:bg-surface-hover hover:text-text-primary"
          >
            <X className="size-4" />
          </button>
        </div>
      </div>

      <div className="relative flex-1 overflow-hidden bg-white">
        {isInline && solution.inlineHtml ? (
          <iframe
            key={`${solution.id}-${reloadKey}`}
            srcDoc={solution.inlineHtml}
            title={solution.title}
            sandbox="allow-scripts"
            className="h-full w-full border-0 bg-white"
          />
        ) : (
          <iframe
            key={`${solution.html_url}-${reloadKey}`}
            src={solution.html_url}
            title={solution.title}
            className="h-full w-full border-0 bg-white"
          />
        )}
      </div>
    </div>
  );
});

VisionSolutionPanel.displayName = 'VisionSolutionPanel';

export default VisionSolutionPanel;
