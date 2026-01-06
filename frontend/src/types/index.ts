export interface User {
  username: string;
  token: string;
}

export interface LoginResponse {
  success: boolean;
  token?: string;
  message?: string;
  error?: string;
  expires_in?: string;
}

export interface LeaseFile {
  filename: string;
  size: number;
  stored_path: string;
  document_type?: 'amendment' | 'letter' | 'other' | 'main_lease';
}

export interface FolderSummary {
  folder_id: string;
  folder_name: string;
  total_files: number;
  main_lease: string | null;
  uploaded_by: string;
  created_at: string;
  source_path?: string;
  source_category?: 'new' | 'old' | 'unknown';
}

export interface FolderDetails {
  success: boolean;
  folder_id: string;
  folder_name: string;
  source_path: string;
  uploaded_by: string;
  created_at: string;
  main_lease: LeaseFile | null;
  amendments: LeaseFile[];
  letters: LeaseFile[];
  other_documents: LeaseFile[];
  sub_files: LeaseFile[];
  total_files: number;
  error?: string;
}

export interface FolderListResponse {
  success: boolean;
  total_folders: number;
  folders: FolderSummary[];
}

export interface UploadResult {
  success: boolean;
  processed?: Array<{
    folder_name: string;
    total_files: number;
    main_lease: string;
  }>;
  skipped?: Array<{
    folder_name: string;
    reason: string;
  }>;
  errors?: Array<{
    folder_name: string;
    error: string;
  }>;
  summary?: {
    parent_folder: string;
    total_subfolders: number;
    total_processed: number;
    total_skipped: number;
    total_errors: number;
  };
  error?: string;
}
