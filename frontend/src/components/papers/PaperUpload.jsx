import { useState } from 'react';
import { errorMessage } from '../../api/client';
import { FiUpload, FiFile, FiLink, FiX, FiGlobe } from 'react-icons/fi';
import { uploadPaper, bulkUploadPapers, importFromDOI, importFromArxiv } from '../../api/paperApi';

function PaperUpload({ workspaceId, onUploadComplete }) {
    const [files, setFiles] = useState([]);
    const [doi, setDoi] = useState('');
    const [arxivId, setArxivId] = useState('');
    const [isUploading, setIsUploading] = useState(false);
    const [uploadType, setUploadType] = useState('file');
    const [message, setMessage] = useState('');

    const handleFileChange = (e) => {
        setFiles(Array.from(e.target.files));
        setMessage('');
    };

    const handleUpload = async () => {
        if (files.length === 0) return;
        setIsUploading(true);
        setMessage('');

        try {
            let response;
            if (uploadType === 'bulk' && files.length > 1) {
                response = await bulkUploadPapers(workspaceId, files);
            } else {
                response = await uploadPaper(workspaceId, files[0]);
            }
            setMessage(`${response.message}`);
            setFiles([]);
            if (onUploadComplete) onUploadComplete(response);
        } catch (error) {
            setMessage(`Upload failed: ${errorMessage(error, 'Please try again.')}`);
        } finally {
            setIsUploading(false);
        }
    };

    const handleDOIUpload = async () => {
        if (!doi) return;
        setIsUploading(true);
        setMessage('');

        try {
            const response = await importFromDOI(workspaceId, doi);
            setMessage(`${response.message}`);
            setDoi('');
            if (onUploadComplete) onUploadComplete(response);
        } catch (error) {
            setMessage(`DOI import failed: ${errorMessage(error, 'Please try again.')}`);
        } finally {
            setIsUploading(false);
        }
    };

    const handleArxivImport = async () => {
        if (!arxivId.trim()) return;
        setIsUploading(true);
        setMessage('');

        try {
            const response = await importFromArxiv(workspaceId, arxivId);
            setMessage(`Imported "${response.paper.title}" with its PDF`);
            setArxivId('');
            if (onUploadComplete) onUploadComplete(response);
        } catch (error) {
            setMessage(`arXiv import failed: ${errorMessage(error, 'Please try again.')}`);
        } finally {
            setIsUploading(false);
        }
    };

    return (
        <div className="paper-upload">
            <h3>Add a paper</h3>
            
            <div className="upload-tabs">
                <button className={uploadType === 'file' ? 'active' : ''} onClick={() => { setUploadType('file'); setMessage(''); }}>
                    <FiUpload /> Upload
                </button>
                <button className={uploadType === 'bulk' ? 'active' : ''} onClick={() => { setUploadType('bulk'); setMessage(''); }}>
                    <FiFile /> Bulk
                </button>
                <button className={uploadType === 'arxiv' ? 'active' : ''} onClick={() => { setUploadType('arxiv'); setMessage(''); }}>
                    <FiGlobe /> arXiv
                </button>
                <button className={uploadType === 'doi' ? 'active' : ''} onClick={() => { setUploadType('doi'); setMessage(''); }}>
                    <FiLink /> DOI
                </button>
            </div>

            {uploadType === 'arxiv' ? (
                <div className="doi-input">
                    <input
                        type="text"
                        placeholder="arXiv id or link, e.g. 2311.12098"
                        value={arxivId}
                        onChange={(e) => setArxivId(e.target.value)}
                        onKeyDown={(e) => e.key === 'Enter' && handleArxivImport()}
                    />
                    <button onClick={handleArxivImport} disabled={!arxivId.trim() || isUploading}>
                        {isUploading ? 'Importing...' : 'Import with PDF'}
                    </button>
                </div>
            ) : uploadType === 'doi' ? (
                <div className="doi-input">
                    <input 
                        type="text" 
                        placeholder="DOI, e.g. 10.1038/s41586-024-07000-0 (details only, no PDF)"
                        value={doi}
                        onChange={(e) => setDoi(e.target.value)}
                    />
                    <button onClick={handleDOIUpload} disabled={!doi || isUploading}>
                        {isUploading ? 'Importing...' : 'Import'}
                    </button>
                </div>
            ) : (
                <div className="file-input">
                    <input type="file" accept=".pdf" multiple={uploadType === 'bulk'} onChange={handleFileChange} />
                    {files.length > 0 && (
                        <div className="file-info">
                            <span>{files.length} file{files.length > 1 ? 's' : ''} selected</span>
                            <button onClick={() => setFiles([])}><FiX /></button>
                        </div>
                    )}
                    <button onClick={handleUpload} disabled={!files.length || isUploading}>
                        {isUploading ? 'Uploading...' : `Upload ${files.length > 1 ? 'All' : 'Paper'}`}
                    </button>
                </div>
            )}

            {message && <div className="upload-message">{message}</div>}
        </div>
    );
}

export default PaperUpload;