import React, { useState } from 'react';
import Header from './Header';
import FolderList from './FolderList';
import FolderDetails from './FolderDetails';
import './Dashboard.css';

const Dashboard: React.FC = () => {
  const [selectedFolder, setSelectedFolder] = useState<string | null>(null);

  const handleSelectFolder = (folderName: string) => {
    setSelectedFolder(folderName);
  };

  const handleCloseDetails = () => {
    setSelectedFolder(null);
  };

  return (
    <div className="dashboard">
      <Header />
      <main className="dashboard-content">
        <div className="dashboard-grid">
          <div className={`dashboard-sidebar ${selectedFolder ? 'has-selection' : ''}`}>
            <FolderList
              onSelectFolder={handleSelectFolder}
              selectedFolder={selectedFolder}
            />
          </div>
          <div className={`dashboard-main ${selectedFolder ? 'show-details' : ''}`}>
            <FolderDetails
              folderName={selectedFolder}
              onClose={handleCloseDetails}
            />
          </div>
        </div>
      </main>
    </div>
  );
};

export default Dashboard;
