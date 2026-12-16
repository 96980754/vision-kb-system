import { memo, useEffect, useMemo, useRef } from 'react';
import { useAtom } from 'jotai';
import {
  CheckCircle2,
  Code2,
  Download,
  ExternalLink,
  FileDown,
  FileSpreadsheet,
  FileText,
  Image as ImageIcon,
  PanelRightOpen,
} from 'lucide-react';
import type { TMessageContentParts } from 'librechat-data-provider';
import {
  activeVisionSolutionAtom,
  downloadInlinePreview,
  extractVisionSolutions,
  openInlinePreviewInNewTab,
  type VisionSolutionExport,
} from './state';
import { cn } from '~/utils';

interface VisionSolutionCardsProps {
  content?: Array<TMessageContentParts | undefined>;
  isSubmitting?: boolean;
  conversationId?: string | null;
}

const VisionSolutionCardItem = memo(
  ({
    solution,
    isActive,
    onPreview,
  }: {
    solution: VisionSolutionExport;
    isActive: boolean;
    onPreview: (sol: VisionSolutionExport) => void;
  }) => {
    const isInline = solution.kind !== 'solution';
    const isSvg = solution.kind === 'svg';

    const badgeText =
      solution.kind === 'solution'
        ? '方案已生成'
        : isSvg
          ? 'SVG 实时可预览'
          : 'HTML 实时可预览';

    const subtitle =
      solution.kind === 'solution'
        ? `支持右侧实时预览离线方案书，或一键下载标准 Word / Excel BOM 交付文档${solution.generated_at ? ` · ${solution.generated_at}` : ''}`
        : isSvg
          ? '已自动识别模型输出的 SVG 矢量代码，支持右侧实时渲染预览与本地下载'
          : '已自动识别模型输出的 HTML 页面代码，支持右侧实时渲染预览与本地下载';

    return (
      <div
        className={cn(
          'mt-3 rounded-xl border p-3.5 transition-colors',
          isActive
            ? 'border-blue-500/60 bg-blue-50/40 dark:border-blue-400/50 dark:bg-blue-950/20'
            : 'border-border-medium bg-surface-secondary/70 hover:border-border-heavy',
        )}
      >
        <div className="flex flex-wrap items-start justify-between gap-2">
          <div className="flex min-w-0 items-start gap-2.5">
            <div className="mt-0.5 flex size-9 shrink-0 items-center justify-center rounded-lg bg-blue-600/10 text-blue-600 dark:bg-blue-400/15 dark:text-blue-400">
              {solution.kind === 'solution' ? (
                <FileText className="size-4.5" />
              ) : isSvg ? (
                <ImageIcon className="size-4.5" />
              ) : (
                <Code2 className="size-4.5" />
              )}
            </div>
            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-2">
                <span className="truncate text-sm font-semibold text-text-primary">
                  {solution.title}
                </span>
                <span className="inline-flex items-center gap-1 rounded-full bg-emerald-500/10 px-2 py-0.5 text-[11px] font-medium text-emerald-700 dark:text-emerald-400">
                  <CheckCircle2 className="size-3" />
                  {badgeText}
                </span>
              </div>
              <p className="mt-0.5 text-xs text-text-secondary">{subtitle}</p>
            </div>
          </div>
        </div>

        <div className="mt-3 flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => onPreview(solution)}
            className={cn(
              'inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition-colors',
              isActive
                ? 'bg-blue-600 text-white hover:bg-blue-700'
                : 'border border-border-medium bg-surface-primary text-text-primary hover:bg-surface-hover',
            )}
          >
            <PanelRightOpen className="size-3.5" />
            {isActive
              ? '正在右侧预览'
              : solution.kind === 'solution'
                ? '右侧预览方案书'
                : '右侧实时预览'}
          </button>

          {!isInline && solution.docx_url && (
            <a
              href={solution.docx_url}
              download
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1.5 rounded-lg border border-blue-600/30 bg-blue-600/10 px-3 py-1.5 text-xs font-medium text-blue-700 transition-colors hover:bg-blue-600/20 dark:border-blue-400/30 dark:text-blue-300"
            >
              <FileDown className="size-3.5" />
              下载 Word (.docx)
            </a>
          )}

          {!isInline && solution.xlsx_url && (
            <a
              href={solution.xlsx_url}
              download
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1.5 rounded-lg border border-emerald-600/30 bg-emerald-600/10 px-3 py-1.5 text-xs font-medium text-emerald-700 transition-colors hover:bg-emerald-600/20 dark:border-emerald-400/30 dark:text-emerald-300"
            >
              <FileSpreadsheet className="size-3.5" />
              下载 BOM (.xlsx)
            </a>
          )}

          {!isInline && solution.html_url && (
            <a
              href={solution.html_url}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1.5 rounded-lg border border-border-medium bg-surface-primary px-2.5 py-1.5 text-xs font-medium text-text-secondary transition-colors hover:bg-surface-hover hover:text-text-primary"
            >
              <ExternalLink className="size-3.5" />
              新窗口打开 HTML
            </a>
          )}

          {isInline && (
            <>
              <button
                type="button"
                onClick={() => downloadInlinePreview(solution)}
                className="inline-flex items-center gap-1.5 rounded-lg border border-blue-600/30 bg-blue-600/10 px-3 py-1.5 text-xs font-medium text-blue-700 transition-colors hover:bg-blue-600/20 dark:border-blue-400/30 dark:text-blue-300"
              >
                <Download className="size-3.5" />
                {isSvg ? '下载 SVG (.svg)' : '下载 HTML (.html)'}
              </button>
              <button
                type="button"
                onClick={() => openInlinePreviewInNewTab(solution)}
                className="inline-flex items-center gap-1.5 rounded-lg border border-border-medium bg-surface-primary px-2.5 py-1.5 text-xs font-medium text-text-secondary transition-colors hover:bg-surface-hover hover:text-text-primary"
              >
                <ExternalLink className="size-3.5" />
                新窗口打开
              </button>
            </>
          )}
        </div>
      </div>
    );
  },
);

VisionSolutionCardItem.displayName = 'VisionSolutionCardItem';

/** 记录最近处于流式生成中的会话时间戳，防止 final 事件导致消息重挂载时漏掉自动弹出右侧预览 */
const RECENT_SUBMIT_TTL_MS = 6000;
const recentSubmitByConvo = new Map<string, number>();
const autoOpenedIds = new Set<string>();

function isRecentlySubmitting(conversationId?: string | null): boolean {
  const key = conversationId || 'new';
  const last = recentSubmitByConvo.get(key) ?? recentSubmitByConvo.get('new');
  return last != null && Date.now() - last <= RECENT_SUBMIT_TTL_MS;
}

const VisionSolutionCards = memo(
  ({ content, isSubmitting = false, conversationId }: VisionSolutionCardsProps) => {
    const [activeSolution, setActiveSolution] = useAtom(activeVisionSolutionAtom);
    const solutions = useMemo(
      () => extractVisionSolutions(content, conversationId),
      [content, conversationId],
    );

    const seenIdsRef = useRef<Set<string> | null>(null);
    const wasSubmittingRef = useRef<boolean>(isSubmitting);

    useEffect(() => {
      const convoKey = conversationId || 'new';
      if (isSubmitting) {
        recentSubmitByConvo.set(convoKey, Date.now());
      }

      const liveTurn =
        isSubmitting || wasSubmittingRef.current || isRecentlySubmitting(conversationId);

      if (seenIdsRef.current === null) {
        seenIdsRef.current = new Set(solutions.map((item) => item.id));
        if (liveTurn && solutions.length > 0) {
          const latest = solutions[solutions.length - 1];
          if (!autoOpenedIds.has(latest.id)) {
            autoOpenedIds.add(latest.id);
            setActiveSolution(latest);
          }
        }
        wasSubmittingRef.current = isSubmitting;
        return;
      }

      const newlyArrived = solutions.filter((item) => !seenIdsRef.current?.has(item.id));
      for (const item of newlyArrived) {
        seenIdsRef.current.add(item.id);
      }

      if (newlyArrived.length > 0 && liveTurn) {
        const latest = newlyArrived[newlyArrived.length - 1];
        if (!autoOpenedIds.has(latest.id)) {
          autoOpenedIds.add(latest.id);
          setActiveSolution(latest);
        }
      }

      wasSubmittingRef.current = isSubmitting;
    }, [solutions, isSubmitting, conversationId, setActiveSolution]);

    if (solutions.length === 0) {
      return null;
    }

    return (
      <div className="my-2 flex flex-col gap-2" data-testid="vision-solution-cards">
        {solutions.map((solution) => (
          <VisionSolutionCardItem
            key={solution.id}
            solution={solution}
            isActive={activeSolution?.id === solution.id}
            onPreview={setActiveSolution}
          />
        ))}
      </div>
    );
  },
);

VisionSolutionCards.displayName = 'VisionSolutionCards';

export default VisionSolutionCards;
