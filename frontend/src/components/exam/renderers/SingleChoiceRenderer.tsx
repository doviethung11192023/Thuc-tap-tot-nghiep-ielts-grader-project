import React from 'react';
import { BaseRendererProps, ReviewEvidenceAccordion } from './shared';
import { FlagQuestionButton } from './FlagQuestionButton';
import { HighlightableText } from '@/components/exam/annotations/HighlightableText';
import { hasActiveTextSelection } from '@/components/exam/annotations/selection-range-helper';

export const SingleChoiceRenderer: React.FC<BaseRendererProps> = ({ 
  group, 
  mode, 
  userAnswers, 
  flaggedQuestions,
  onAnswerChange, 
  onToggleFlag,
  onSelectEvidence 
}) => {
  const isTrueFalseType = group.question_type.includes('true_false') || group.question_type.includes('yes_no');
  const defaultOptions = isTrueFalseType 
    ? [
        { key: group.question_type.includes('true') ? 'TRUE' : 'YES', text: group.question_type.includes('true') ? 'TRUE' : 'YES' },
        { key: group.question_type.includes('false') ? 'FALSE' : 'NO', text: group.question_type.includes('false') ? 'FALSE' : 'NO' },
        { key: 'NOT GIVEN', text: 'NOT GIVEN' }
      ]
    : group.options_pool || [];

  return (
    <div className="space-y-6">
      {group.questions.map((q) => {
        const questionOptions = q.options_pool && q.options_pool.length > 0 
          ? q.options_pool 
          : defaultOptions;
        const answer = (userAnswers[q.question_number] as string) || '';
        const isCorrect = q.correct_answers?.some(a => a.trim().toLowerCase() === answer.trim().toLowerCase());
        const hasAnswered = answer.trim() !== '';

        let containerClass = "p-4 rounded-lg border transition-colors";
        if (mode === 'review') {
          if (!hasAnswered) containerClass += " border-red-200 bg-red-50/30";
          else if (isCorrect) containerClass += " border-green-200 bg-green-50/30";
          else containerClass += " border-red-200 bg-red-50/30";
        } else {
          containerClass += " border-zinc-100 hover:border-zinc-200";
        }

        return (
          <div 
            key={q.question_number} 
            id={`reading-question-${q.question_number}`}
            className={containerClass}
            onClick={() => {
              if (mode === 'review' && q.evidence_paragraph && onSelectEvidence) {
                onSelectEvidence(q.evidence_paragraph, q.evidence_quote || '');
              }
            }}
          >
            <div className="flex gap-3 items-start">
              <span className="font-semibold w-6 shrink-0 bg-zinc-100 h-6 flex items-center justify-center rounded-full text-sm text-zinc-700 mt-0.5">
                {q.question_number}
              </span>
              <div className="flex-1 min-w-0">
                <div className="flex items-start justify-between gap-2 mb-3">
                  <div className="flex-1 min-w-0">
                    {q.prompt && (
                      <p className="text-zinc-800 font-medium">
                        {mode === 'exam' ? (
                          <HighlightableText
                            scopeId={`q:${q.question_number}:prompt`}
                            scopeLabel={`Câu ${q.question_number}`}
                            text={q.prompt}
                          />
                        ) : (
                          q.prompt
                        )}
                      </p>
                    )}
                  </div>
                  {mode === 'exam' && onToggleFlag && (
                    <FlagQuestionButton
                      label={String(q.question_number)}
                      isFlagged={Boolean(flaggedQuestions?.[q.question_number])}
                      onClick={() => onToggleFlag(q.question_number)}
                    />
                  )}
                </div>
                
                <div className="space-y-2">
                  {questionOptions.map(opt => {
                    const isSelected = answer.trim().toLowerCase() === opt.key.trim().toLowerCase() || 
                                       answer.trim().toLowerCase() === opt.text.trim().toLowerCase();
                    
                    let radioClass = "flex items-center gap-3 p-3 rounded-md border cursor-pointer transition-colors ";
                    if (mode === 'review') {
                      const isCorrectOption = q.correct_answers?.some(a => 
                        a.trim().toLowerCase() === opt.key.trim().toLowerCase() || 
                        a.trim().toLowerCase() === opt.text.trim().toLowerCase()
                      );
                      if (isCorrectOption) {
                        radioClass += "border-green-500 bg-green-50 text-green-800 font-medium";
                      } else if (isSelected && !isCorrect) {
                        radioClass += "border-red-500 bg-red-50 text-red-800";
                      } else {
                        radioClass += "border-zinc-200 opacity-50";
                      }
                    } else {
                      radioClass += isSelected ? "border-[#932120] bg-red-50" : "border-zinc-200 hover:bg-zinc-50";
                    }

                    return (
                      <label
                        key={opt.key}
                        className={radioClass}
                        onClick={(e) => {
                          if (mode === 'exam' && hasActiveTextSelection()) {
                            e.preventDefault();
                          }
                        }}
                      >
                        <input
                          type="radio"
                          name={`q-${q.question_number}`}
                          value={opt.key}
                          checked={isSelected}
                          onChange={() => mode === 'exam' && onAnswerChange?.(q.question_number, opt.key)}
                          disabled={mode === 'review'}
                          className="w-4 h-4 text-[#932120] focus:ring-[#932120] border-zinc-300"
                        />
                        <span className="text-sm">
                          {!isTrueFalseType && <span className="font-semibold mr-2">{opt.key}.</span>}
                          {mode === 'exam' ? (
                            <HighlightableText
                              scopeId={`q:${q.question_number}:opt:${opt.key}`}
                              scopeLabel={`Câu ${q.question_number} · ${opt.key}`}
                              text={opt.text}
                            />
                          ) : (
                            opt.text
                          )}
                        </span>
                      </label>
                    );
                  })}
                </div>

                {mode === 'review' && !isCorrect && q.correct_answers && q.correct_answers.length > 0 && (
                  <div className="mt-3 text-sm font-medium text-green-700 bg-green-50 px-3 py-2 rounded-md border border-green-200 inline-block">
                    Đáp án đúng: {q.correct_answers.join(' / ')}
                  </div>
                )}
                
                {mode === 'review' && (
                  <ReviewEvidenceAccordion explanation={q.explanation} evidenceQuote={q.evidence_quote} />
                )}
              </div>
            </div>
          </div>
        );
      })}
    </div>
  );
};
