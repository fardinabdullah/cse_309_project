import { useState } from 'react';
import { errorMessage } from '../../api/client';
import { FiUpload, FiFile, FiLink, FiX, FiGlobe } from 'react-icons/fi';
import { uploadPaper, bulkUploadPapers, importFromDOI, importFromArxiv, searchArxiv } from '../../api/paperApi';

// An arXiv id or link, such as 2311.12098, arXiv:2311.12098v2 or astro-ph/0601001
const ARXIV_ID = /^\s*(arxiv:\s*)?(\d{4}\.\d{4,5}|[a-z-]+(\.[a-z]{2})?\/\d{7})(v\d+)?\s*$|arxiv\.org\/(abs|pdf)\//i;

function PaperUpload({ workspaceId, onUploadComplete }) {
    const [files, setFiles] = useState([]);
    const [doi, setDoi] = useState('');
    const [arxivId, setArxivId] = useState('');
    const [arxivResults, setArxivResults] = useState(null);
    const [importingId, setImportingId] = useState(null);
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

    const isArxivId = ARXIV_ID.test(arxivId);

    const importArxiv = async (id) => {
        setImportingId(id);
        setIsUploading(true);
        setMessage('');
        try {
            const response = await importFromArxiv(workspaceId, id);
            setMessage(`Imported "${response.paper.title}" with its PDF`);
            setArxivResults((results) => results?.map((r) =>
                r.arxiv_id === response.paper.arxiv_id ? { ...r, already_added: true } : r));
            if (isArxivId) setArxivId('');
            if (onUploadComplete) onUploadComplete(response);
        } catch (error) {
            setMessage(`arXiv import failed: ${errorMessage(error, 'Please try again.')}`);
        } finally {
            setIsUploading(false);
            setImportingId(null);
        }
    };

    const handleArxiv = async () => {
        if (!arxivId.trim()) return;
        if (isArxivId) {
            importArxiv(arxivId);
            return;
        }
        setIsUploading(true);
        setMessage('');
        try {
            const { results } = await searchArxiv(workspaceId, arxivId);
            setArxivResults(results);
            if (!results.length) setMessage('No arXiv papers matched those words.');
        } catch (error) {
            setMessage(`arXiv search failed: ${errorMessage(error, 'Please try again.')}`);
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
                <div>
                    <div className="doi-input">
                        <input
                            type="text"
                            placeholder="Search words, or an arXiv id or link such as 2311.12098"
                            value={arxivId}
                            onChange={(e) => setArxivId(e.target.value)}
                            onKeyDown={(e) => e.key === 'Enter' && handleArxiv()}
                        />
                        <button onClick={handleArxiv} disabled={!arxivId.trim() || isUploading}>
                            {isUploading && !importingId ? 'Searching...'
                                : isArxivId ? (isUploading ? 'Importing...' : 'Import with PDF') : 'Search arXiv'}
                        </button>
                    </div>
                    <p className="upload-hint">
                        Paste an id to import it straight away, or type words to search titles, abstracts and authors.
                    </p>
                    {arxivResults && arxivResults.length > 0 && (
                        <ul className="arxiv-results">
                            {arxivResults.map((result) => (
                                <li key={result.arxiv_id}>
                                    <div className="result-info">
                                        <h5>{result.title}</h5>
                                        <p>{result.authors} · {result.year} · <a href={`https://arxiv.org/abs/${result.arxiv_id}`}
                                            target="_blank" rel="noreferrer">{result.arxiv_id}</a></p>
                                        <p>{result.abstract.length > 260 ? `${result.abstract.slice(0, 260)}...` : result.abstract}</p>
                                    </div>
                                    <button onClick={() => importArxiv(result.arxiv_id)}
                                            disabled={result.already_added || isUploading}>
                                        {result.already_added ? 'Added'
                                            : importingId === result.arxiv_id ? 'Importing...' : 'Import'}
                                    </button>
                                </li>
                            ))}
                        </ul>
                    )}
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