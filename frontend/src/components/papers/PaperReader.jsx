import { useState, useEffect, useRef } from 'react';
import { 
    FiArrowLeft, 
    FiClock, 
    FiBook, 
    FiBarChart2, 
    FiSearch, 
    FiZoomIn, 
    FiZoomOut, 
    FiMaximize,
    FiMinimize
} from 'react-icons/fi';
import TopicRating from './TopicRating';
import { getPaperFile, getProgress, saveProgress, searchInPaper } from '../../api/paperApi';
import { errorMessage } from '../../api/client';

function PaperReader({ paper, workspaceId, onBack }) {
    const paperId = paper.file_id;
    const totalPages = paper.pages || 0;

    const [currentPage, setCurrentPage] = useState(1);
    const [progress, setProgress] = useState(null);
    const [sections, setSections] = useState([]);
    const [loading, setLoading] = useState(true);
    const [pdfUrl, setPdfUrl] = useState(null);
    const [pdfError, setPdfError] = useState('');
    const [savingProgress, setSavingProgress] = useState(false);
    const [saveError, setSaveError] = useState('');
    const [searchQuery, setSearchQuery] = useState('');
    const [searchResults, setSearchResults] = useState(null);
    const [searchError, setSearchError] = useState('');
    const [zoomLevel, setZoomLevel] = useState(100);
    const [isFullscreen, setIsFullscreen] = useState(false);
    const pdfContainerRef = useRef(null);

    useEffect(() => {
        let cancelled = false;
        let url = null;

        const loadProgress = async () => {
            try {
                const data = await getProgress(workspaceId, paperId);
                if (cancelled) return;
                setProgress(data.progress);
                setSections(data.sections);
                setCurrentPage(data.progress.current_page || 1);
            } catch (error) {
                if (!cancelled) setSaveError(errorMessage(error, 'Could not load your progress'));
            } finally {
                if (!cancelled) setLoading(false);
            }
        };

        const loadPdf = async () => {
            if (!paper.file_path) {
                setPdfError('This paper was imported by DOI, so there is no PDF to show.');
                return;
            }
            try {
                const blob = await getPaperFile(workspaceId, paperId);
                if (cancelled) return;
                url = URL.createObjectURL(blob);
                setPdfUrl(url);
            } catch (error) {
                if (cancelled) return;
                setPdfError(error.response?.status === 404
                    ? 'This PDF is no longer on the server. Upload it again to read it.'
                    : errorMessage(error, 'Could not load the PDF'));
            }
        };

        loadProgress();
        loadPdf();

        return () => {
            cancelled = true;
            if (url) URL.revokeObjectURL(url);
        };
    }, [paper, paperId, workspaceId]);

    useEffect(() => {
        const handleFullscreenChange = () => setIsFullscreen(!!document.fullscreenElement);
        document.addEventListener('fullscreenchange', handleFullscreenChange);
        return () => document.removeEventListener('fullscreenchange', handleFullscreenChange);
    }, []);

    const goToPage = async (page) => {
        setCurrentPage(page);
        setSavingProgress(true);
        setSaveError('');
        try {
            const data = await saveProgress(workspaceId, paperId, page);
            setProgress(data.progress);
            setSections(data.sections);
        } catch (error) {
            setSaveError(errorMessage(error, 'Could not save your progress'));
        } finally {
            setSavingProgress(false);
        }
    };

    const zoomIn = () => setZoomLevel(Math.min(200, zoomLevel + 10));
    const zoomOut = () => setZoomLevel(Math.max(50, zoomLevel - 10));

    const toggleFullscreen = () => {
        if (document.fullscreenElement) {
            document.exitFullscreen();
        } else {
            pdfContainerRef.current?.requestFullscreen();
        }
    };

    const handleSearch = async () => {
        if (!searchQuery.trim()) return;
        setSearchError('');
        try {
            const data = await searchInPaper(workspaceId, paperId, searchQuery);
            setSearchResults(data.results);
        } catch (error) {
            setSearchResults(null);
            setSearchError(errorMessage(error, 'Search failed'));
        }
    };

    if (loading) {
        return <div className="reader-loading">Loading paper...</div>;
    }

    const percentage = progress?.progress_percentage || 0;
    const lastRead = progress?.last_read ? new Date(progress.last_read).toLocaleString() : 'Not started';

    return (
        <div className="paper-reader">
            {/* Header */}
            <div className="reader-header">
                <button className="back-btn" onClick={onBack}>
                    <FiArrowLeft /> Back to Papers
                </button>
                <h2>{paper.title || 'Untitled Paper'}</h2>
                <div className="reader-meta">
                    <span><FiBook /> {paper.authors || 'Unknown Author'}</span>
                    <span>{paper.year || 'Unknown Year'}</span>
                </div>
            </div>

            {/* Progress Section */}
            <div className="reader-progress-section">
                <div className="progress-card">
                    <h3>Reading Progress</h3>
                    <div className="progress-bar-container">
                        <div
                            className="progress-bar-fill"
                            style={{ width: `${percentage}%` }}
                        ></div>
                    </div>
                    <div className="progress-stats">
                        <span><FiBook /> Page {progress?.current_page || 0} of {totalPages}</span>
                        <span><FiBarChart2 /> {percentage}% Complete</span>
                        <span><FiClock /> Last read: {lastRead}</span>
                    </div>
                    {saveError && <div className="save-message error">{saveError}</div>}
                </div>

                <div className="sections-card">
                    <h3>Sections</h3>
                    {sections && sections.length > 0 ? (
                        <div className="sections-list">
                            {sections.map((section, index) => (
                                <div key={index} className="section-item">
                                    <span className={`section-status ${section.is_completed ? 'complete' : 'pending'}`}>
                                        {section.is_completed ? 'Complete' : 'Not finished'}
                                    </span>
                                    <span className="section-name">{section.name}</span>
                                </div>
                            ))}
                        </div>
                    ) : (
                        <p className="no-sections">No sections detected</p>
                    )}
                </div>
            </div>

            {/* PDF Viewer */}
            <div className="pdf-viewer">
                <div className="pdf-toolbar">
                    <h3>PDF Viewer</h3>
                    <div className="pdf-toolbar-controls">
                        <button onClick={zoomOut} title="Zoom Out">
                            <FiZoomOut />
                        </button>
                        <span className="zoom-level">{zoomLevel}%</span>
                        <button onClick={zoomIn} title="Zoom In">
                            <FiZoomIn />
                        </button>
                        <button 
                            onClick={toggleFullscreen} 
                            title={isFullscreen ? 'Exit Fullscreen' : 'Fullscreen'}
                            style={{
                                background: isFullscreen ? 'rgba(59, 130, 246, 0.3)' : '',
                                color: isFullscreen ? '#60a5fa' : ''
                            }}
                        >
                            {isFullscreen ? <FiMinimize /> : <FiMaximize />}
                        </button>
                    </div>
                </div>

                <div className="pdf-container" ref={pdfContainerRef} style={{ position: 'relative' }}>
                    {pdfUrl ? (
                        <iframe
                            key={pdfUrl + currentPage}
                            src={`${pdfUrl}#page=${currentPage}`}
                            title={paper.title}
                            width="100%"
                            height="600px"
                            className="pdf-iframe"
                            style={{ zoom: zoomLevel / 100 }}
                        />
                    ) : pdfError ? (
                        <div className="pdf-loading"><p>{pdfError}</p></div>
                    ) : (
                        <div className="pdf-loading">
                            <div className="loading-spinner"></div>
                            <p>Loading PDF...</p>
                        </div>
                    )}
                </div>

                <div className="pdf-controls">
                    <button
                        onClick={() => goToPage(currentPage - 1)}
                        disabled={currentPage <= 1 || savingProgress}
                    >
                        Previous
                    </button>
                    <span>Page {totalPages ? currentPage : 0} of {totalPages}</span>
                    <button
                        onClick={() => goToPage(currentPage + 1)}
                        disabled={currentPage >= totalPages || savingProgress}
                    >
                        Next
                    </button>
                </div>
            </div>

            {/* Search Section */}
            <div className="paper-search-section">
                <h3>Search within this paper</h3>
                <div className="paper-search-bar">
                    <input
                        type="text"
                        placeholder="Search in this paper..."
                        value={searchQuery}
                        onChange={(e) => setSearchQuery(e.target.value)}
                        onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
                    />
                    <button onClick={handleSearch}>
                        <FiSearch /> Search
                    </button>
                </div>
                {searchError && <p className="no-results">{searchError}</p>}
                {searchResults && (
                    <div className="search-results">
                        <p>{searchResults.length} {searchResults.length === 1 ? 'result' : 'results'}</p>
                        {searchResults.map((result, i) => (
                            <div key={i} className="search-result-item">
                                <span className="page-number">Page {result.page}:</span>
                                <span className="result-text">{result.text}</span>
                            </div>
                        ))}
                    </div>
                )}
            </div>

            <TopicRating paperId={paperId} workspaceId={workspaceId} />
        </div>
    );
}

export default PaperReader;
