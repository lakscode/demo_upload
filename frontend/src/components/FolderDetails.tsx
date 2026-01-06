import React, { useState, useEffect } from 'react';
import apiService from '../services/api';
import { FolderDetails as FolderDetailsType } from '../types';
import './FolderDetails.css';

interface FolderDetailsProps {
  folderName: string | null;
  onClose: () => void;
}

const FolderDetails: React.FC<FolderDetailsProps> = ({ folderName, onClose }) => {
  const [details, setDetails] = useState<FolderDetailsType | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    if (folderName) {
      fetchDetails();
    } else {
      setDetails(null);
    }
  }, [folderName]);

  const fetchDetails = async () => {
    if (!folderName) return;
    setLoading(true);
    setError('');
    const result = await apiService.getFolderDetails(folderName);
    if (result.success) {
      setDetails(result);
    } else {
      setError(result.error || 'Failed to load folder details');
    }
    setLoading(false);
  };

  const formatDate = (dateStr: string) => {
    return new Date(dateStr).toLocaleString('en-US', {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  };

  const formatFileSize = (bytes: number) => {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  const getFileIcon = (filename: string) => {
    const ext = filename.split('.').pop()?.toLowerCase();
    if (['pdf'].includes(ext || '')) {
      return (
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" className="file-icon pdf">
          <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
          <polyline points="14,2 14,8 20,8" />
          <line x1="16" y1="13" x2="8" y2="13" />
          <line x1="16" y1="17" x2="8" y2="17" />
          <polyline points="10,9 9,9 8,9" />
        </svg>
      );
    }
    if (['doc', 'docx'].includes(ext || '')) {
      return (
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" className="file-icon doc">
          <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
          <polyline points="14,2 14,8 20,8" />
          <line x1="16" y1="13" x2="8" y2="13" />
          <line x1="16" y1="17" x2="8" y2="17" />
          <line x1="10" y1="9" x2="8" y2="9" />
        </svg>
      );
    }
    return (
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" className="file-icon default">
        <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
        <polyline points="14,2 14,8 20,8" />
      </svg>
    );
  };

  if (!folderName) {
    return (
      <div className="folder-details">
        <div className="folder-details-empty">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z" />
          </svg>
          <h3>Select a folder</h3>
          <p>Choose a folder from the list to view its contents</p>
        </div>
      </div>
    );
  }

  if (loading) {
    return (
      <div className="folder-details">
        <div className="folder-details-loading">
          <div className="loading-spinner-large"></div>
          <p>Loading folder details...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="folder-details">
        <div className="folder-details-error">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <circle cx="12" cy="12" r="10" />
            <line x1="12" y1="8" x2="12" y2="12" />
            <line x1="12" y1="16" x2="12.01" y2="16" />
          </svg>
          <h3>Error loading folder</h3>
          <p>{error}</p>
          <button onClick={fetchDetails}>Try Again</button>
        </div>
      </div>
    );
  }

  if (!details) return null;

  return (
    <div className="folder-details">
      <div className="folder-details-header">
        <button className="back-button" onClick={onClose}>
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <polyline points="15,18 9,12 15,6" />
          </svg>
        </button>
        <div className="folder-details-title">
          <h2>{details.folder_name}</h2>
          <span className="uploaded-by">Uploaded by {details.uploaded_by}</span>
        </div>
      </div>

      <div className="folder-details-content">
        <div className="folder-stats">
          <div className="stat-card">
            <div className="stat-icon">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
                <polyline points="14,2 14,8 20,8" />
              </svg>
            </div>
            <div className="stat-info">
              <span className="stat-value">{details.total_files}</span>
              <span className="stat-label">Total Files</span>
            </div>
          </div>
          <div className="stat-card">
            <div className="stat-icon">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <rect x="3" y="4" width="18" height="18" rx="2" ry="2" />
                <line x1="16" y1="2" x2="16" y2="6" />
                <line x1="8" y1="2" x2="8" y2="6" />
                <line x1="3" y1="10" x2="21" y2="10" />
              </svg>
            </div>
            <div className="stat-info">
              <span className="stat-value">{formatDate(details.created_at).split(',')[0]}</span>
              <span className="stat-label">Upload Date</span>
            </div>
          </div>
        </div>

        {details.main_lease && (
          <div className="main-lease-section">
            <h3>
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <polygon points="12,2 15.09,8.26 22,9.27 17,14.14 18.18,21.02 12,17.77 5.82,21.02 7,14.14 2,9.27 8.91,8.26" />
              </svg>
              Main Lease Document
            </h3>
            <div className="file-card main">
              <div className="file-card-icon">
                {getFileIcon(details.main_lease.filename)}
              </div>
              <div className="file-card-info">
                <h4>{details.main_lease.filename}</h4>
                <span className="file-size">{formatFileSize(details.main_lease.size)}</span>
              </div>
              <div className="file-card-badge">
                <span>Main Lease</span>
              </div>
            </div>
          </div>
        )}

        {details.amendments && details.amendments.length > 0 && (
          <div className="sub-files-section amendments-section">
            <h3>
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7" />
                <path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z" />
              </svg>
              Amendments ({details.amendments.length})
            </h3>
            <div className="files-grid">
              {details.amendments.map((file, index) => (
                <div key={index} className="file-card amendment">
                  <div className="file-card-icon">
                    {getFileIcon(file.filename)}
                  </div>
                  <div className="file-card-info">
                    <h4>{file.filename}</h4>
                    <span className="file-size">{formatFileSize(file.size)}</span>
                  </div>
                  <div className="file-card-badge amendment-badge">
                    <span>Amendment</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {details.letters && details.letters.length > 0 && (
          <div className="sub-files-section letters-section">
            <h3>
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z" />
                <polyline points="22,6 12,13 2,6" />
              </svg>
              Letters & Correspondence ({details.letters.length})
            </h3>
            <div className="files-grid">
              {details.letters.map((file, index) => (
                <div key={index} className="file-card letter">
                  <div className="file-card-icon">
                    {getFileIcon(file.filename)}
                  </div>
                  <div className="file-card-info">
                    <h4>{file.filename}</h4>
                    <span className="file-size">{formatFileSize(file.size)}</span>
                  </div>
                  <div className="file-card-badge letter-badge">
                    <span>Letter</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {details.other_documents && details.other_documents.length > 0 && (
          <div className="sub-files-section other-section">
            <h3>
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
                <polyline points="14,2 14,8 20,8" />
              </svg>
              Other Documents ({details.other_documents.length})
            </h3>
            <div className="files-grid">
              {details.other_documents.map((file, index) => (
                <div key={index} className="file-card">
                  <div className="file-card-icon">
                    {getFileIcon(file.filename)}
                  </div>
                  <div className="file-card-info">
                    <h4>{file.filename}</h4>
                    <span className="file-size">{formatFileSize(file.size)}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {details.sub_files?.length === 0 && !details.main_lease && (
          <div className="no-files">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
              <polyline points="14,2 14,8 20,8" />
            </svg>
            <p>No files in this folder</p>
          </div>
        )}
      </div>
    </div>
  );
};

export default FolderDetails;
