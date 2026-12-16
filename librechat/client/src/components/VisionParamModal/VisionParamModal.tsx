import React, { memo, useState } from 'react';
import { SlidersHorizontal, X } from 'lucide-react';
import { Dialog, DialogPanel, DialogTitle, Transition, TransitionChild } from '@headlessui/react';
import { Button, TooltipAnchor, DIALOG_SCRIM_CLASS } from '@librechat/client';
import { useChatFormContext } from '~/Providers';
import { cn } from '~/utils';

export type VisionSceneMode = '2d_area' | 'linescan' | '3d_profile' | 'multi_station';

export interface QuickScenario {
  label: string;
  tag: string;
  prompt: string;
}

export const VISION_QUICK_SCENARIOS: QuickScenario[] = [
  {
    label: '2D 表面缺陷选型',
    tag: '2D 面阵',
    prompt:
      '需要设计一套 2D 金属外壳表面划痕检测方案：视场 FOV=120mm，最小缺陷 0.15mm，工作距离约 300mm，节拍 1.5 秒/件，主流价格档位，请计算光学参数、推荐相机/镜头/光源并生成方案书。',
  },
  {
    label: '刹车盘多工位复合方案',
    tag: '多工位',
    prompt:
      '针对汽车刹车盘检测：端面需要定位+表面缺陷检测+孔位位置度测量（公差 0.05mm，采用图像亚像素拟合避免分辨率虚高），圆周侧面需要旋转线扫检测划痕。请输出多工位复合选型方案与总 BOM。',
  },
  {
    label: '轴棒旋转线扫选型',
    tag: '线阵旋转',
    prompt:
      '电机金属轴棒圆柱外表面缺陷检测（直径 40mm、长度 120mm，最小缺陷 0.1mm），拟采用旋转机构+线阵相机+线光源方案，请完成光学计算与硬件选型推荐。',
  },
  {
    label: '常见视觉故障排查',
    tag: '故障诊断',
    prompt:
      '海康威视 GigE 面阵工业相机在产线运行中偶发丢帧，且金属表面反光导致划痕对比度不足，请结合知识库给出排查步骤与打光改进建议。',
  },
];

const GEOMETRY_OPTIONS = [
  { value: 'flat_specular', label: '平面/高反光金属或玻璃' },
  { value: 'cylinder_shaft', label: '轴棒/圆柱类（旋转线扫）' },
  { value: 'disc_ring_hybrid', label: '盘环/刹车盘类（端面面阵+圆周线阵）' },
  { value: 'multi_face_box', label: '多面箱体/壳体（多相机正交）' },
  { value: 'continuous_web', label: '大幅面连续卷材/薄膜' },
  { value: '3d_height_profile', label: '3D 高度/焊锡/平面度' },
];

const MODE_OPTIONS: Array<{ value: VisionSceneMode; label: string }> = [
  { value: '2d_area', label: '2D 面阵检测/测量' },
  { value: 'linescan', label: '线阵/旋转线扫' },
  { value: '3d_profile', label: '3D 轮廓与定位' },
  { value: 'multi_station', label: '多工位复合方案' },
];

const TIER_OPTIONS = ['不限', '经济', '主流', '高端'];

function VisionParamModal() {
  const methods = useChatFormContext();
  const [open, setOpen] = useState(false);
  const [mode, setMode] = useState<VisionSceneMode>('2d_area');
  const [geometry, setGeometry] = useState('flat_specular');
  const [fovMm, setFovMm] = useState('120');
  const [minDefectMm, setMinDefectMm] = useState('0.15');
  const [wdMm, setWdMm] = useState('300');
  const [taktOrSpeed, setTaktOrSpeed] = useState('1.5 秒/件');
  const [priceTier, setPriceTier] = useState('主流');
  const [useSubpixel, setUseSubpixel] = useState(false);
  const [extraNotes, setExtraNotes] = useState('');

  const handleApply = () => {
    const modeLabel = MODE_OPTIONS.find((item) => item.value === mode)?.label ?? mode;
    const geomLabel = GEOMETRY_OPTIONS.find((item) => item.value === geometry)?.label ?? geometry;
    const lines = [
      `请为以下机器视觉需求进行确定性光学计算、14 品牌库内硬件选型并生成离线视觉方案书：`,
      `- 方案形态：${modeLabel}`,
      `- 工件几何外形：${geomLabel}`,
      fovMm.trim() ? `- 视场尺寸 (FOV)：${fovMm.trim()} mm` : '',
      minDefectMm.trim()
        ? `- ${useSubpixel ? '位置度/测量公差（启用图像边缘/圆心亚像素拟合模式）' : '最小缺陷尺寸'}：${minDefectMm.trim()} mm`
        : '',
      wdMm.trim() ? `- 工作距离 (WD)：${wdMm.trim()} mm` : '',
      taktOrSpeed.trim() ? `- 节拍 / 产线速度：${taktOrSpeed.trim()}` : '',
      priceTier !== '不限' ? `- 价格档位偏好：${priceTier}` : '',
      extraNotes.trim() ? `- 补充要求：${extraNotes.trim()}` : '',
    ].filter(Boolean);

    methods.setValue('text', lines.join('\n'), { shouldValidate: true, shouldDirty: true });
    setOpen(false);
    requestAnimationFrame(() => {
      const textarea = document.getElementById('prompt-textarea') as HTMLTextAreaElement | null;
      textarea?.focus();
    });
  };

  return (
    <>
      <TooltipAnchor
        description="快速录入 2D/3D 视觉选型参数"
        render={
          <button
            type="button"
            onClick={() => setOpen(true)}
            data-testid="vision-param-modal-trigger"
            className="border-border-light bg-surface-secondary text-text-secondary hover:bg-surface-hover hover:text-text-primary inline-flex h-8 shrink-0 items-center gap-1.5 rounded-full border px-2.5 text-xs font-medium transition-colors"
          >
            <SlidersHorizontal className="h-3.5 w-3.5" aria-hidden="true" />
            <span>参数录入</span>
          </button>
        }
      />

      <Transition appear show={open}>
        <Dialog as="div" className="relative z-[140]" onClose={() => setOpen(false)}>
          <TransitionChild
            enter="ease-out duration-200"
            enterFrom="opacity-0"
            enterTo="opacity-100"
            leave="ease-in duration-150"
            leaveFrom="opacity-100"
            leaveTo="opacity-0"
          >
            <div className={cn('fixed inset-0', DIALOG_SCRIM_CLASS)} aria-hidden="true" />
          </TransitionChild>
          <div className="fixed inset-0 flex items-center justify-center p-4">
            <TransitionChild
              enter="ease-out duration-200"
              enterFrom="opacity-0 scale-95"
              enterTo="opacity-100 scale-100"
              leave="ease-in duration-150"
              leaveFrom="opacity-100 scale-100"
              leaveTo="opacity-0 scale-95"
            >
              <DialogPanel className="bg-surface-dialog border-border-light text-text-primary w-full max-w-lg rounded-2xl border p-5 shadow-2xl">
                <div className="border-border-light mb-4 flex items-center justify-between border-b pb-3">
                  <DialogTitle className="text-base font-semibold">
                    2D / 3D 机器视觉参数快捷录入
                  </DialogTitle>
                  <button
                    type="button"
                    onClick={() => setOpen(false)}
                    aria-label="关闭"
                    className="text-text-secondary hover:bg-surface-hover rounded-lg p-1"
                  >
                    <X className="h-4 w-4" />
                  </button>
                </div>

                <div className="space-y-3.5 text-sm">
                  <div>
                    <label className="text-text-secondary mb-1.5 block text-xs font-medium">
                      方案形态
                    </label>
                    <div className="grid grid-cols-2 gap-2">
                      {MODE_OPTIONS.map((opt) => (
                        <button
                          key={opt.value}
                          type="button"
                          onClick={() => setMode(opt.value)}
                          className={cn(
                            'rounded-lg border px-3 py-1.5 text-left text-xs font-medium transition-colors',
                            mode === opt.value
                              ? 'border-blue-500 bg-blue-500/10 text-blue-600 dark:text-blue-400'
                              : 'border-border-light bg-surface-secondary text-text-primary hover:bg-surface-hover',
                          )}
                        >
                          {opt.label}
                        </button>
                      ))}
                    </div>
                  </div>

                  <div>
                    <label className="text-text-secondary mb-1 block text-xs font-medium">
                      工件几何外形（用于自动匹配运动与光路拓扑）
                    </label>
                    <select
                      value={geometry}
                      onChange={(e) => setGeometry(e.target.value)}
                      className="border-border-light bg-surface-secondary text-text-primary w-full rounded-lg border px-3 py-2 text-xs"
                    >
                      {GEOMETRY_OPTIONS.map((item) => (
                        <option key={item.value} value={item.value}>
                          {item.label}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div className="grid grid-cols-2 gap-3">
                    <div>
                      <label className="text-text-secondary mb-1 block text-xs font-medium">
                        视场 FOV (mm)
                      </label>
                      <input
                        type="text"
                        value={fovMm}
                        onChange={(e) => setFovMm(e.target.value)}
                        placeholder="如 120 或 120x80"
                        className="border-border-light bg-surface-secondary text-text-primary w-full rounded-lg border px-3 py-1.5 text-xs"
                      />
                    </div>
                    <div>
                      <label className="text-text-secondary mb-1 block text-xs font-medium">
                        {useSubpixel ? '位置度/测量公差 (mm)' : '最小缺陷尺寸 (mm)'}
                      </label>
                      <input
                        type="text"
                        value={minDefectMm}
                        onChange={(e) => setMinDefectMm(e.target.value)}
                        placeholder="如 0.15"
                        className="border-border-light bg-surface-secondary text-text-primary w-full rounded-lg border px-3 py-1.5 text-xs"
                      />
                    </div>
                    <div>
                      <label className="text-text-secondary mb-1 block text-xs font-medium">
                        工作距离 WD (mm)
                      </label>
                      <input
                        type="text"
                        value={wdMm}
                        onChange={(e) => setWdMm(e.target.value)}
                        placeholder="如 300"
                        className="border-border-light bg-surface-secondary text-text-primary w-full rounded-lg border px-3 py-1.5 text-xs"
                      />
                    </div>
                    <div>
                      <label className="text-text-secondary mb-1 block text-xs font-medium">
                        节拍 / 产线速度
                      </label>
                      <input
                        type="text"
                        value={taktOrSpeed}
                        onChange={(e) => setTaktOrSpeed(e.target.value)}
                        placeholder="如 1.5 秒/件 或 600 mm/s"
                        className="border-border-light bg-surface-secondary text-text-primary w-full rounded-lg border px-3 py-1.5 text-xs"
                      />
                    </div>
                  </div>

                  <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
                    <label className="inline-flex cursor-pointer items-center gap-2 text-xs">
                      <input
                        type="checkbox"
                        checked={useSubpixel}
                        onChange={(e) => setUseSubpixel(e.target.checked)}
                        className="rounded"
                      />
                      <span>位置度/尺寸采用图像亚像素拟合计算</span>
                    </label>
                    <div className="flex items-center gap-1.5">
                      <span className="text-text-secondary text-xs">价格档位：</span>
                      {TIER_OPTIONS.map((tier) => (
                        <button
                          key={tier}
                          type="button"
                          onClick={() => setPriceTier(tier)}
                          className={cn(
                            'rounded-md border px-2 py-0.5 text-xs transition-colors',
                            priceTier === tier
                              ? 'border-blue-500 bg-blue-500/10 text-blue-600 dark:text-blue-400'
                              : 'border-border-light bg-surface-secondary text-text-secondary',
                          )}
                        >
                          {tier}
                        </button>
                      ))}
                    </div>
                  </div>

                  <div>
                    <label className="text-text-secondary mb-1 block text-xs font-medium">
                      补充说明（可选：多工位要求、品牌偏好、现场环境光等）
                    </label>
                    <textarea
                      rows={2}
                      value={extraNotes}
                      onChange={(e) => setExtraNotes(e.target.value)}
                      placeholder="例如：需同时包含定位与表面划痕检测，优先海康威视或奥普特"
                      className="border-border-light bg-surface-secondary text-text-primary w-full rounded-lg border px-3 py-1.5 text-xs"
                    />
                  </div>
                </div>

                <div className="mt-5 flex justify-end gap-2">
                  <Button variant="outline" size="sm" onClick={() => setOpen(false)}>
                    取消
                  </Button>
                  <Button variant="default" size="sm" onClick={handleApply}>
                    一键填入提问
                  </Button>
                </div>
              </DialogPanel>
            </TransitionChild>
          </div>
        </Dialog>
      </Transition>
    </>
  );
}

export default memo(VisionParamModal);
