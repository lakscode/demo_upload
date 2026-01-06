import axios, { AxiosInstance } from 'axios';
import { LoginResponse, FolderListResponse, FolderDetails, UploadResult } from '../types';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:5000';

class ApiService {
  private api: AxiosInstance;
  private token: string | null = null;

  constructor() {
    this.api = axios.create({
      baseURL: API_BASE_URL,
      headers: {
        'Content-Type': 'application/json',
      },
    });

    // Load token from localStorage
    this.token = localStorage.getItem('token');

    // Add request interceptor to include token
    this.api.interceptors.request.use((config) => {
      if (this.token) {
        config.headers.Authorization = `Bearer ${this.token}`;
      }
      return config;
    });

    // Add response interceptor to handle 401
    this.api.interceptors.response.use(
      (response) => response,
      (error) => {
        if (error.response?.status === 401) {
          this.logout();
          window.location.href = '/';
        }
        return Promise.reject(error);
      }
    );
  }

  setToken(token: string) {
    this.token = token;
    localStorage.setItem('token', token);
  }

  logout() {
    this.token = null;
    localStorage.removeItem('token');
  }

  isAuthenticated(): boolean {
    return !!this.token;
  }

  async login(username: string, password: string): Promise<LoginResponse> {
    try {
      const response = await this.api.post<LoginResponse>('/api/login', {
        username,
        password,
      });
      if (response.data.success && response.data.token) {
        this.setToken(response.data.token);
      }
      return response.data;
    } catch (error: any) {
      return {
        success: false,
        error: error.response?.data?.error || 'Login failed',
      };
    }
  }

  async register(username: string, password: string): Promise<LoginResponse> {
    try {
      const response = await this.api.post<LoginResponse>('/api/register', {
        username,
        password,
      });
      return response.data;
    } catch (error: any) {
      return {
        success: false,
        error: error.response?.data?.error || 'Registration failed',
      };
    }
  }

  async getFolders(): Promise<FolderListResponse> {
    try {
      const response = await this.api.get<FolderListResponse>('/api/folders');
      return response.data;
    } catch (error: any) {
      return {
        success: false,
        total_folders: 0,
        folders: [],
      };
    }
  }

  async getFolderDetails(folderName: string): Promise<FolderDetails> {
    try {
      const response = await this.api.get<FolderDetails>(`/api/folders/${encodeURIComponent(folderName)}`);
      return response.data;
    } catch (error: any) {
      return {
        success: false,
        folder_id: '',
        folder_name: folderName,
        source_path: '',
        uploaded_by: '',
        created_at: '',
        main_lease: null,
        amendments: [],
        letters: [],
        other_documents: [],
        sub_files: [],
        total_files: 0,
        error: error.response?.data?.error || 'Failed to fetch folder details',
      };
    }
  }

  async uploadFolder(folderName: string): Promise<UploadResult> {
    try {
      const response = await this.api.post<UploadResult>('/api/upload/folder', {
        folder_name: folderName,
      });
      return response.data;
    } catch (error: any) {
      return {
        success: false,
        error: error.response?.data?.error || 'Upload failed',
      };
    }
  }
}

export const apiService = new ApiService();
export default apiService;
