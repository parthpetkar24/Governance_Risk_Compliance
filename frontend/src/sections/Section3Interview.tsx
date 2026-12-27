import React, { useMemo, useState } from 'react';
import { SectionHeader } from '../components/SectionHeader';
import type { OrganizationProfile, Question, QuestionResponse, ResponseStatus } from '../lib/types';

type ModuleTab = 'Core' | 'Sector' | 'AI governance' | 'Privacy and regulation';

const MODULE_TABS: ModuleTab[] = ['Core', 'Sector', 'AI governance', 'Privacy and regulation'];

interface Section3Props {
  profile: OrganizationProfile;
  questions: Question[];
  responses: Record<string, QuestionResponse>;
  onSaveResponse: (
    questionId: string,
    payload: Omit<QuestionResponse, 'question_id' | 'updated_at'>,
  ) => void;
}

export const Section3Interview: React.FC<Section3Props> = ({
  profile,
  questions,
  responses,
  onSaveResponse,
}) => {
  const [activeTab, setActiveTab] = useState<ModuleTab>('Core');

  const aiModuleActive = useMemo(() => {
    const ai01 = responses['AI01'];
    if (ai01 && ai01.status === 'answered' && Array.isArray(ai01.answer)) {
      return ai01.answer.length > 0 && !ai01.answer.every((x) => String(x).toLowerCase() === 'none');
    }
    return profile.ai_roles.length > 0 && !profile.ai_roles.every((r) => r.toLowerCase() === 'none');
  }, [profile.ai_roles, responses]);

  const isQuestionVisible = (q: Question): boolean => {
    if (!q.showIf) return true;
    if (q.showIf.aiModuleActive && !aiModuleActive) return false;
    if (q.showIf.sectorSelected && !profile.sectors.includes(q.showIf.sectorSelected)) return false;
    return true;
  };

  const questionsByTab = useMemo(() => {
    const map: Record<ModuleTab, Question[]> = {
      Core: [],
      Sector: [],
      'AI governance': [],
      'Privacy and regulation': [],
    };
    for (const q of questions) {
      if (isQuestionVisible(q)) {
        map[q.module].push(q);
      }
    }
    return map;
  }, [questions, profile.sectors, aiModuleActive]);

  const countAnswered = (list: Question[]) =>
    list.filter((q) => {
      const r = responses[q.id];
      return r && r.status !== 'unanswered';
    }).length;

  const currentQuestions = questionsByTab[activeTab];

  const getResp = (qid: string): QuestionResponse =>
    responses[qid] || {
      question_id: qid,
      answer: null,
      status: 'unanswered',
      note: '',
      evidence_ref: '',
    };

  const updateResp = (
    qid: string,
    patch: Partial<Omit<QuestionResponse, 'question_id' | 'updated_at'>>,
  ) => {
    const cur = getResp(qid);
    onSaveResponse(qid, {
      answer: patch.answer !== undefined ? patch.answer : cur.answer,
      status: patch.status !== undefined ? patch.status : cur.status,
      note: patch.note !== undefined ? patch.note : cur.note,
      evidence_ref: patch.evidence_ref !== undefined ? patch.evidence_ref : cur.evidence_ref,
    });
  };

  const setSpecialStatus = (qid: string, nextStatus: ResponseStatus) => {
    const cur = getResp(qid);
    if (cur.status === nextStatus) {
      updateResp(qid, { status: 'unanswered', answer: null });
    } else {
      updateResp(qid, { status: nextStatus, answer: null });
    }
  };

  return (
    <section id="interview" className="ledger-section" aria-label="Interview">
      <SectionHeader
        numeral="§3"
        title="Interview"
        subtitle="Answer operational questions by module. Conditional questions appear automatically. Every change autosaves to SQLite."
      />

      <div className="module-tabs" role="tablist" aria-label="Interview modules">
        {MODULE_TABS.map((tab) => {
          const list = questionsByTab[tab];
          const done = countAnswered(list);
          return (
            <button
              key={tab}
              type="button"
              role="tab"
              aria-selected={activeTab === tab}
              className={`module-tab ${activeTab === tab ? 'active' : ''}`}
              onClick={() => setActiveTab(tab)}
            >
              <span>{tab}</span>
              <span className="counter-mono">
                {done}/{list.length}
              </span>
            </button>
          );
        })}
      </div>

      {activeTab === 'Sector' && currentQuestions.length === 0 && (
        <div className="notice-bar">
          No sector modules selected in §2 Organization. Select one or more sectors above to display sector-specific questions.
        </div>
      )}

      <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
        {currentQuestions.map((q) => {
          const resp = getResp(q.id);
          const mappedControls = [...q.maps.iso27001, ...q.maps.iso42001];
          const isSpecial = resp.status === 'not_sure' || resp.status === 'not_applicable';

          return (
            <div key={q.id} className="panel-plain" data-question-id={q.id}>
              <div style={{ display: 'flex', justifyContent: 'space-between', gap: 12, flexWrap: 'wrap', alignItems: 'baseline' }}>
                <div style={{ display: 'flex', gap: 10, alignItems: 'baseline', flex: 1 }}>
                  <span className="mono" style={{ fontWeight: 600, fontSize: '0.9rem' }}>
                    {q.id}
                  </span>
                  <span style={{ fontWeight: 600 }}>{q.text}</span>
                </div>
                <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', alignItems: 'center' }}>
                  {q.sector && <span className="counter-mono">{q.sector}</span>}
                  {mappedControls.length > 0 && (
                    <span className="field-hint mono">Maps: {mappedControls.slice(0, 5).join(', ')}{mappedControls.length > 5 ? '…' : ''}</span>
                  )}
                </div>
              </div>

              <div className="field-hint" style={{ marginTop: 4, marginBottom: 10 }}>
                {q.help}
              </div>

              <div className="grid-12" style={{ alignItems: 'start' }}>
                <div className="col-6 field-group">
                  {q.type === 'yesno' && (
                    <div className="segmented" role="group" aria-label={`${q.id} answer`}>
                      {['Yes', 'No'].map((opt) => (
                        <button
                          key={opt}
                          type="button"
                          className={resp.status === 'answered' && resp.answer === opt ? 'active-lime' : ''}
                          onClick={() => updateResp(q.id, { status: 'answered', answer: opt })}
                        >
                          {opt}
                        </button>
                      ))}
                    </div>
                  )}

                  {(q.type === 'single' || q.type === 'scale') && (
                    <div className="chip-grid">
                      {q.options.map((opt) => {
                        const selected = resp.status === 'answered' && resp.answer === opt;
                        return (
                          <button
                            key={opt}
                            type="button"
                            className={`choice-pill ${selected ? 'selected' : ''}`}
                            onClick={() => updateResp(q.id, { status: 'answered', answer: opt })}
                          >
                            {opt}
                          </button>
                        );
                      })}
                    </div>
                  )}

                  {q.type === 'multi' && (
                    <div className="chip-grid">
                      {q.options.map((opt) => {
                        const arr = Array.isArray(resp.answer) ? resp.answer : [];
                        const selected = resp.status === 'answered' && arr.includes(opt);
                        return (
                          <button
                            key={opt}
                            type="button"
                            className={`choice-pill ${selected ? 'selected' : ''}`}
                            onClick={() => {
                              let next: string[];
                              if (opt === 'none') {
                                next = ['none'];
                              } else {
                                const clean = arr.filter((x) => x !== 'none');
                                next = clean.includes(opt) ? clean.filter((x) => x !== opt) : [...clean, opt];
                              }
                              updateResp(q.id, {
                                status: next.length ? 'answered' : 'unanswered',
                                answer: next,
                              });
                            }}
                          >
                            {opt}
                          </button>
                        );
                      })}
                    </div>
                  )}

                  {(q.type === 'text' || q.type === 'number') && (
                    <textarea
                      className="textarea"
                      disabled={isSpecial}
                      placeholder={isSpecial ? `Marked as ${resp.status.replace('_', ' ')}` : 'Enter factual operational details...'}
                      value={typeof resp.answer === 'string' || typeof resp.answer === 'number' ? String(resp.answer) : ''}
                      onChange={(e) => {
                        const val = e.target.value;
                        updateResp(q.id, {
                          status: val.trim() ? 'answered' : 'unanswered',
                          answer: val,
                        });
                      }}
                    />
                  )}

                  <div style={{ display: 'flex', gap: 8, marginTop: 6 }}>
                    <button
                      type="button"
                      className={`choice-pill ${resp.status === 'not_sure' ? 'selected' : ''}`}
                      onClick={() => setSpecialStatus(q.id, 'not_sure')}
                    >
                      Not sure
                    </button>
                    <button
                      type="button"
                      className={`choice-pill ${resp.status === 'not_applicable' ? 'selected' : ''}`}
                      onClick={() => setSpecialStatus(q.id, 'not_applicable')}
                    >
                      Not applicable
                    </button>
                  </div>
                </div>

                <div className="col-3 field-group">
                  <label className="field-label" htmlFor={`note-${q.id}`}>
                    Note
                  </label>
                  <input
                    id={`note-${q.id}`}
                    className="input"
                    placeholder="Reviewer note or caveat"
                    value={resp.note}
                    onChange={(e) => updateResp(q.id, { note: e.target.value })}
                  />
                </div>

                <div className="col-3 field-group">
                  <label className="field-label" htmlFor={`ev-${q.id}`}>
                    Evidence reference
                  </label>
                  <input
                    id={`ev-${q.id}`}
                    className="input"
                    placeholder={q.evidenceHint}
                    value={resp.evidence_ref}
                    onChange={(e) => updateResp(q.id, { evidence_ref: e.target.value })}
                  />
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
};
