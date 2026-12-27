import type {
  CatalogueControl,
  JurisdictionOverlay,
  JurisdictionSummary,
  OrganizationProfile,
  Question,
  QuestionResponse,
  SoARow,
  StandardKey,
  StandardStatus,
} from './types';

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const resp = await fetch(url, init);
  if (!resp.ok) {
    let detail = `Request failed (${resp.status})`;
    try {
      const data = await resp.json();
      if (typeof data.detail === 'string') {
        detail = data.detail;
      } else if (data.detail?.message) {
        detail = data.detail.message;
      }
    } catch {
      // ignore non-json error body
    }
    throw new Error(detail);
  }
  return resp.json() as Promise<T>;
}

export const api = {
  getStandards: () => request<Record<StandardKey, StandardStatus>>('/api/standards'),

  uploadStandardPdf: async (standard: StandardKey, file: File): Promise<StandardStatus> => {
    const fd = new FormData();
    fd.append('file', file);
    return request<StandardStatus>(`/api/standards/${standard}/upload`, {
      method: 'POST',
      body: fd,
    });
  },

  updateStandardManual: (standard: StandardKey, controls: CatalogueControl[]) =>
    request<StandardStatus>(`/api/standards/${standard}/manual`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ controls }),
    }),

  resetStandardSeed: (standard: StandardKey) =>
    request<StandardStatus>(`/api/standards/${standard}/reset-seed`, { method: 'POST' }),

  toggleIncludeControlText: (standard: StandardKey, includeControlText: boolean) =>
    request<StandardStatus>(`/api/standards/${standard}/include-text`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ include_control_text: includeControlText }),
    }),

  getProfile: () => request<OrganizationProfile>('/api/profile'),

  saveProfile: (profile: OrganizationProfile) =>
    request<OrganizationProfile>('/api/profile', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(profile),
    }),

  getQuestions: () =>
    request<{ questions: Question[]; responses: Record<string, QuestionResponse> }>('/api/questions'),

  saveResponse: (questionId: string, payload: Omit<QuestionResponse, 'question_id' | 'updated_at'>) =>
    request<QuestionResponse>(`/api/responses/${questionId}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),

  getSoa: () => request<{ rows: SoARow[]; unjustified_exclusions: string[] }>('/api/soa'),

  regenerateSoa: () =>
    request<{ rows: SoARow[]; unjustified_exclusions: string[] }>('/api/soa/regenerate', {
      method: 'POST',
    }),

  patchSoaRow: (
    standard: StandardKey,
    controlId: string,
    patch: Partial<Pick<SoARow, 'applicable' | 'justification' | 'implementation_status' | 'control_owner'>>,
  ) =>
    request<SoARow>(`/api/soa/${standard}/${controlId}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(patch),
    }),

  resetSoaRow: (standard: StandardKey, controlId: string) =>
    request<SoARow>(`/api/soa/${standard}/${controlId}/reset`, { method: 'POST' }),

  listJurisdictions: () => request<JurisdictionSummary[]>('/api/jurisdictions'),

  getRegulatory: () => request<JurisdictionOverlay[]>('/api/regulatory'),

  downloadExcel: async (): Promise<void> => {
    const resp = await fetch('/api/export/excel');
    if (!resp.ok) {
      const err = await resp.json().catch(() => ({}));
      throw new Error(err.detail?.message || 'Unable to export Excel workbook.');
    }
    const blob = await resp.blob();
    const disposition = resp.headers.get('Content-Disposition') || '';
    const match = disposition.match(/filename="([^"]+)"/);
    const filename = match ? match[1] : 'Annex_SoA_Workbook.xlsx';
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  },

  downloadJson: async (): Promise<void> => {
    const resp = await fetch('/api/export/json');
    if (!resp.ok) throw new Error('Unable to export JSON state.');
    const blob = await resp.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `Annex_State_${new Date().toISOString().slice(0, 10)}.json`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  },

  importJson: async (file: File) => {
    const text = await file.text();
    const parsed = JSON.parse(text);
    return request<{ status: string; responses: number }>('/api/import/json', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(parsed),
    });
  },

  resetWorkspace: () => request<{ status: string }>('/api/reset', { method: 'POST' }),

  loadSampleData: () =>
    request<{ status: string; responses: number }>('/api/sample', { method: 'POST' }),
};
