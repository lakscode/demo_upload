import React, { useState, useEffect } from 'react';
import apiService from '../services/api';
import { FolderSummary } from '../types';
import './FolderList.css';

interface FolderListProps {
  onSelectFolder: (folderName: string) => void;
  selectedFolder: string | null;
}

const FolderList: React.FC<FolderListProps> = ({ onSelectFolder, selectedFolder }) => {
  const [folders, setFolders] = useState<FolderSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [searchTerm, setSearchTerm] = useState('');
  const [newFoldersExpanded, setNewFoldersExpanded] = useState(true);
  const [oldFoldersExpanded, setOldFoldersExpanded] = useState(true);

  const fetchFolders = async () => {
    setLoading(true);
    setError('');
    const result = await apiService.getFolders();
    if (result.success) {
      setFolders(result.folders);
    } else {
      setError('Failed to load folders');
    }
    setLoading(false);
  };

  useEffect(() => {
    fetchFolders();
  }, []);

  const filteredFolders = folders.filter((folder) =>
    folder.folder_name.toLowerCase().includes(searchTerm.toLowerCase())
  );

  // Separate folders by source category
  const newFolders = filteredFolders.filter((folder) => folder.source_category === 'new');
  const oldFolders = filteredFolders.filter((folder) => folder.source_category === 'old' || folder.source_category === 'unknown' || !folder.source_category);

  const formatDate = (dateStr: string) => {
    return new Date(dateStr).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
    });
  };

  const formatFileSize = (bytes: number) => {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i];
  };

  if (loading) {
    return (
      <div className="folder-list">
        <div className="folder-list-header">
          <h2>Lease Folders</h2>
        </div>
        <div className="folder-list-loading">
          <div className="loading-spinner-large"></div>
          <p>Loading folders...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="folder-list">
      <div className="folder-list-header">
        <h2>Lease Folders</h2>
        <span className="folder-count">{folders.length} folders</span>
      </div>

      <div className="folder-search">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
          <circle cx="11" cy="11" r="8" />
          <path d="M21 21l-4.35-4.35" />
        </svg>
        <input
          type="text"
          placeholder="Search folders..."
          value={searchTerm}
          onChange={(e) => setSearchTerm(e.target.value)}
        />
      </div>

      {error && (
        <div className="folder-error">
          <p>{error}</p>
          <button onClick={fetchFolders}>Retry</button>
        </div>
      )}

      <div className="folder-items">
        {filteredFolders.length === 0 ? (
          <div className="folder-empty">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z" />
            </svg>
            <p>{searchTerm ? 'No folders match your search' : 'No folders uploaded yet'}</p>
          </div>
        ) : (
          <>
            {/* New Folders Section */}
            {newFolders.length > 0 && (
              <div className="folder-section">
                <div
                  className="folder-section-header new-section"
                  onClick={() => setNewFoldersExpanded(!newFoldersExpanded)}
                >
                  <svg
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="2"
                    className={`section-chevron ${newFoldersExpanded ? 'expanded' : ''}`}
                  >
                    <polyline points="6,9 12,15 18,9" />
                  </svg>
                  <h3>Folder 2</h3>
                  <span className="section-count">{newFolders.length}</span>
                </div>
                {newFoldersExpanded && newFolders.map((folder) => (
                  <div
                    key={folder.folder_id}
                    className={`folder-item new-folder ${selectedFolder === folder.folder_name ? 'selected' : ''}`}
                    onClick={() => onSelectFolder(folder.folder_name)}
                  >
                    <div className="folder-item-icon">
                      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                        <path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z" />
                      </svg>
                    </div>
                    <div className="folder-item-content">
                      <h3>{folder.folder_name}</h3>
                      <div className="folder-item-meta">
                        <span className="meta-item">
                          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                            <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
                            <polyline points="14,2 14,8 20,8" />
                          </svg>
                          {folder.total_files} files
                        </span>
                        <span className="meta-item">
                          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                            <rect x="3" y="4" width="18" height="18" rx="2" ry="2" />
                            <line x1="16" y1="2" x2="16" y2="6" />
                            <line x1="8" y1="2" x2="8" y2="6" />
                            <line x1="3" y1="10" x2="21" y2="10" />
                          </svg>
                          {formatDate(folder.created_at)}
                        </span>
                      </div>
                      {folder.main_lease && (
                        <div className="folder-main-lease">
                          <span className="main-lease-badge">Main Lease</span>
                          <span className="main-lease-name">{folder.main_lease}</span>
                        </div>
                      )}
                    </div>
                    <div className="folder-item-arrow">
                      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                        <polyline points="9,18 15,12 9,6" />
                      </svg>
                    </div>
                  </div>
                ))}
              </div>
            )}

            {/* Old Folders Section */}
            {oldFolders.length > 0 && (
              <div className="folder-section">
                <div
                  className="folder-section-header old-section"
                  onClick={() => setOldFoldersExpanded(!oldFoldersExpanded)}
                >
                  <svg
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="2"
                    className={`section-chevron ${oldFoldersExpanded ? 'expanded' : ''}`}
                  >
                    <polyline points="6,9 12,15 18,9" />
                  </svg>
                  <h3>Folder 1</h3>
                  <span className="section-count">{oldFolders.length}</span>
                </div>
                {oldFoldersExpanded && oldFolders.map((folder) => (
                  <div
                    key={folder.folder_id}
                    className={`folder-item ${selectedFolder === folder.folder_name ? 'selected' : ''}`}
                    onClick={() => onSelectFolder(folder.folder_name)}
                  >
                    <div className="folder-item-icon">
                      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                        <path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z" />
                      </svg>
                    </div>
                    <div className="folder-item-content">
                      <h3>{folder.folder_name}</h3>
                      <div className="folder-item-meta">
                        <span className="meta-item">
                          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                            <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
                            <polyline points="14,2 14,8 20,8" />
                          </svg>
                          {folder.total_files} files
                        </span>
                        <span className="meta-item">
                          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                            <rect x="3" y="4" width="18" height="18" rx="2" ry="2" />
                            <line x1="16" y1="2" x2="16" y2="6" />
                            <line x1="8" y1="2" x2="8" y2="6" />
                            <line x1="3" y1="10" x2="21" y2="10" />
                          </svg>
                          {formatDate(folder.created_at)}
                        </span>
                      </div>
                      {folder.main_lease && (
                        <div className="folder-main-lease">
                          <span className="main-lease-badge">Main Lease</span>
                          <span className="main-lease-name">{folder.main_lease}</span>
                        </div>
                      )}
                    </div>
                    <div className="folder-item-arrow">
                      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                        <polyline points="9,18 15,12 9,6" />
                      </svg>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
};

export default FolderList;
