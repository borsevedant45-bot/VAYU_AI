export interface ActionEvidenceReference {
  source_id: string;
  title: string;
  publisher: string;
  url: string;
  licence_terms: string;
  review_status: 'source-checked';
}

export interface IndoorActionLibraryItem {
  action_id: string;
  category: 'indoor';
  trigger: string;
  preconditions: string[];
  exclusions: string[];
  safety_flags: string[];
  evidence: ActionEvidenceReference[];
  english_text: string;
  hindi_text: string;
  review_status: 'source-checked';
  review_date: string;
  current_applicability: 'not_assessed';
}

export interface IndoorActionLibraryResponse {
  schema_version: '1.0';
  library_version: string;
  actions: IndoorActionLibraryItem[];
}

/** In-memory self-report; not an independently validated evidence receipt. */
export interface SessionActionReport {
  action_id: string;
  completion_status: 'User-reported';
  reported_at: string;
}
