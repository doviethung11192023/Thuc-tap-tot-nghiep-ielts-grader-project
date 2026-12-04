import React from 'react';
import { BaseRendererProps } from './shared';
import { QUESTION_RENDERER_REGISTRY } from './index';
import { InlineFillBlankRenderer } from './InlineFillBlankRenderer';
import { ExamDiagramImage } from './ExamDiagramImage';
import { HighlightableText } from '@/components/exam/annotations/HighlightableText';

export const QuestionGroupRenderer: React.FC<BaseRendererProps> = React.memo(function QuestionGroupRenderer({
  group,
  mode,
  ...props
}) {
  const Renderer = QUESTION_RENDERER_REGISTRY[group.question_type] || InlineFillBlankRenderer;
  const rendersOwnDiagram = group.question_type === 'diagram_labelling' || group.question_type === 'map_labelling';

  const startNum = group.questions[0]?.question_number || '';
  const endNum = group.questions[group.questions.length - 1]?.question_number || '';
  const groupScopeBase = group.group_id || `${startNum}-${endNum}`;

  return (
    <div className="mb-8 rounded-lg border border-zinc-200 p-6 bg-white shadow-sm">
      <div className="mb-6 bg-zinc-50 p-4 rounded-md border border-zinc-100">
        <h3 className="font-semibold text-zinc-900 mb-1">
          Questions {startNum} - {endNum}
        </h3>
        {group.instruction && (
          <p className="text-sm text-zinc-600 font-medium italic">
            {mode === 'exam' ? (
              <HighlightableText
                scopeId={`g:${groupScopeBase}:inst`}
                scopeLabel={`Hướng dẫn Câu ${startNum}–${endNum}`}
                text={group.instruction}
              />
            ) : (
              group.instruction
            )}
          </p>
        )}
      </div>

      {!rendersOwnDiagram && group.diagram_image_url && (
        <div className="mb-6 border border-zinc-200 rounded-xl overflow-hidden bg-zinc-50 shadow-2xs">
          <ExamDiagramImage
            src={group.diagram_image_url}
            alt="IELTS Map / Diagram"
            className="w-full h-auto object-contain block mx-auto max-h-[520px]"
          />
        </div>
      )}

      <Renderer group={group} mode={mode} {...props} />
    </div>
  );
});
