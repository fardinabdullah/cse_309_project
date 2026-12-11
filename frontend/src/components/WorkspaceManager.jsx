import { useEffect, useState } from "react";
import { FiPlus, FiEdit2, FiTrash2, FiFolder, FiGrid, FiX, FiAlertCircle, FiFileText, FiBook, FiShare2 } from "react-icons/fi";
import ShareDialog from "./ShareDialog";
import { createWorkspace, getWorkspaces, deleteWorkspace, updateWorkspace, getWorkspace } from "../api/workspaceApi";
import { errorMessage } from "../api/client";
import "../styles/workspace.css";

// Paper Components
import PaperUpload from './papers/PaperUpload';
import PaperList from './papers/PaperList';
import PaperSearch from './papers/PaperSearch';
import PaperDashboard from './papers/PaperDashboard';
import PaperReader from './papers/PaperReader';

// Document Components
import DocumentUpload from './documents/DocumentUpload';
import DocumentList from './documents/DocumentList';
import DocumentDashboard from './documents/DocumentDashboard';
import DocumentViewer from './documents/DocumentViewer';

import "../styles/papers.css";
import "../styles/documents.css";
import "../styles/panels.css";

function WorkspaceManager() {
    const [workspaces, setWorkspaces] = useState([]);
    const [formData, setFormData] = useState({ name: "", description: "" });
    const [editingId, setEditingId] = useState(null);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState("");
    const [success, setSuccess] = useState("");
    
    const [selectedWorkspaceId, setSelectedWorkspaceId] = useState(null);
    const [selectedWorkspace, setSelectedWorkspace] = useState(null);
    const [showPapers, setShowPapers] = useState(false);
    const [showDocuments, setShowDocuments] = useState(false);
    const [showReader, setShowReader] = useState(false);
    const [selectedPaper, setSelectedPaper] = useState(null);
    const [showShare, setShowShare] = useState(false);
    
    // Document Viewer States
    const [showDocumentViewer, setShowDocumentViewer] = useState(false);
    const [selectedDocument, setSelectedDocument] = useState(null);

    const scrollToNotification = () => {
        setTimeout(() => {
            const notification = document.querySelector('.notification');
            if (notification) {
                notification.scrollIntoView({ behavior: 'smooth', block: 'center' });
            }
        }, 100);
    };

    const loadWorkspaces = async () => {
        try {
            const data = await getWorkspaces();
            setWorkspaces(data || []);
        } catch (error) {
            setError(errorMessage(error, "Could not load your workspaces."));
        }
    };

    useEffect(() => {
        getWorkspaces()
            .then(setWorkspaces)
            .catch((error) => setError(errorMessage(error, "Could not load your workspaces.")));
    }, []);

    const handleChange = (e) => {
        const { name, value } = e.target;
        setFormData({ ...formData, [name]: value });
    };

    const isDuplicateName = (name, excludeId = null) => {
        return workspaces.some(w => w.name.toLowerCase() === name.toLowerCase() && w._id !== excludeId);
    };

    const handleSubmit = async (e) => {
        e.preventDefault();
        setError("");
        setSuccess("");

        if (isDuplicateName(formData.name, editingId)) {
            const errorMsg = `A workspace named "${formData.name}" already exists. Please use a different name.`;
            setError(errorMsg);
            scrollToNotification();
            setTimeout(() => setError(""), 8000);
            return;
        }

        setLoading(true);

        try {
            if (editingId) {
                await updateWorkspace(editingId, formData);
                setSuccess("Workspace updated successfully");
                scrollToNotification();
            } else {
                await createWorkspace(formData);
                setSuccess("Workspace created successfully");
                scrollToNotification();
            }

            setEditingId(null);
            setFormData({ name: "", description: "" });
            await loadWorkspaces();
        } catch (error) {
            setError(errorMessage(error, "Failed to save workspace. Please try again."));
            scrollToNotification();
        } finally {
            setLoading(false);
            setTimeout(() => {
                setSuccess("");
                setError("");
            }, 8000);
        }
    };

    const handleDelete = async (id) => {
        if (!window.confirm("Are you sure you want to delete this workspace?")) {
            return;
        }

        try {
            await deleteWorkspace(id);
            await loadWorkspaces();
            setSuccess("Workspace deleted successfully");
            scrollToNotification();
            setTimeout(() => setSuccess(""), 3000);
        } catch (error) {
            setError(errorMessage(error, "Failed to delete workspace."));
            scrollToNotification();
            setTimeout(() => setError(""), 4000);
        }
    };

    const handleEdit = (workspace) => {
        setEditingId(workspace._id);
        setFormData({
            name: workspace.name,
            description: workspace.description
        });
        window.scrollTo({ top: 0, behavior: "smooth" });
    };

    const cancelEdit = () => {
        setEditingId(null);
        setFormData({ name: "", description: "" });
    };

    const handleWorkspaceClick = (workspace) => {
        setSelectedWorkspaceId(workspace._id);
        setSelectedWorkspace(workspace);
        setShowPapers(true);
        setShowDocuments(false);
        setShowReader(false);
        setSelectedPaper(null);
        setShowDocumentViewer(false);
        setSelectedDocument(null);
    };

    const handleBackToWorkspaces = () => {
        setShowPapers(false);
        setShowDocuments(false);
        setSelectedWorkspaceId(null);
        setSelectedWorkspace(null);
        setShowReader(false);
        setSelectedPaper(null);
        setShowDocumentViewer(false);
        setSelectedDocument(null);
    };

    const handlePaperUploadComplete = async () => {
        await loadWorkspaces();
        if (selectedWorkspaceId) {
            try {
                const response = await getWorkspace(selectedWorkspaceId);
                setSelectedWorkspace(response);
            } catch (error) {
                console.error('Error refreshing workspace:', error);
            }
        }
    };

    const handlePaperDeleted = async () => {
        if (selectedWorkspaceId) {
            try {
                const response = await getWorkspace(selectedWorkspaceId);
                setSelectedWorkspace(response);
            } catch (error) {
                console.error('Error refreshing papers:', error);
            }
        }
    };

    const handleDocumentUploadComplete = async () => {
        await loadWorkspaces();
        if (selectedWorkspaceId) {
            try {
                const response = await getWorkspace(selectedWorkspaceId);
                setSelectedWorkspace(response);
            } catch (error) {
                console.error('Error refreshing workspace:', error);
            }
        }
    };

    const handleDocumentDeleted = async () => {
        if (selectedWorkspaceId) {
            try {
                const response = await getWorkspace(selectedWorkspaceId);
                setSelectedWorkspace(response);
            } catch (error) {
                console.error('Error refreshing workspace:', error);
            }
        }
    };

    const handlePaperClick = (paper) => {
        setSelectedPaper(paper);
        setShowReader(true);
    };

    const handleBackFromReader = () => {
        setShowReader(false);
        setSelectedPaper(null);
        // Status, progress and notes may have changed while reading
        handlePaperDeleted();
    };

    const handleTopicClick = (paperId) => {
        const papers = selectedWorkspace?.papers || [];
        const paper = papers.find(p => (p._id || p.file_id) === paperId);
        
        if (paper) {
            setSelectedPaper(paper);
            setShowReader(true);
        } else {
            alert('Paper not found. It may have been deleted.');
        }
    };

    // Document Viewer Handlers
    const handleDocumentClick = (document) => {
        setSelectedDocument(document);
        setShowDocumentViewer(true);
    };

    const handleBackFromDocumentViewer = () => {
        setShowDocumentViewer(false);
        setSelectedDocument(null);
    };

    return (
        <div className="workspace-page">
            <div className="workspace-bg">
                <div className="orb orb-1"></div>
                <div className="orb orb-2"></div>
                <div className="orb orb-3"></div>
            </div>

            <div className="workspace-container">
                <header className="workspace-header">
                    <div className="header-left">
                        <div className="brand-badge">
                            <span className="dot"></span>
                            <span>Smart Workspace Manager</span>
                        </div>
                        <h1>
                            {showReader ? 'Reading Paper' : 
                             showDocumentViewer ? 'Viewing Document' :
                             showPapers ? selectedWorkspace?.name || 'Papers' :
                             showDocuments ? selectedWorkspace?.name || 'Documents' :
                             'Your Workspaces'}
                        </h1>
                        <p className="subtitle">
                            {showReader ? selectedPaper?.title || 'Paper' :
                             showDocumentViewer ? selectedDocument?.name || selectedDocument?.filename || 'Document' :
                             showPapers ? `Manage research papers in "${selectedWorkspace?.name}"` :
                             showDocuments ? `Manage documents in "${selectedWorkspace?.name}"` :
                             'Manage your research and project workspaces efficiently'}
                        </p>
                    </div>
                    <div className="header-stats">
                        {!showPapers && !showDocuments && !showReader && !showDocumentViewer && (
                            <div className="stat-card">
                                <span className="stat-number">{workspaces.length}</span>
                                <span className="stat-label">Total Workspaces</span>
                            </div>
                        )}
                        {showPapers && selectedWorkspace && !showReader && !showDocumentViewer && (
                            <div className="stat-card">
                                <span className="stat-number">{selectedWorkspace.papers?.length || 0}</span>
                                <span className="stat-label">Papers</span>
                            </div>
                        )}
                        {showDocuments && selectedWorkspace && !showReader && !showDocumentViewer && (
                            <div className="stat-card">
                                <span className="stat-number">{selectedWorkspace.documents?.length || 0}</span>
                                <span className="stat-label">Documents</span>
                            </div>
                        )}
                    </div>
                </header>

                {/* Error and Success Notifications */}
                {error && (
                    <div className="notification error" style={{
                        display: 'flex',
                        alignItems: 'center',
                        gap: '12px',
                        padding: '16px 20px',
                        borderRadius: '12px',
                        marginBottom: '24px',
                        background: 'rgba(239, 68, 68, 0.15)',
                        border: '1px solid rgba(239, 68, 68, 0.3)',
                        color: '#fca5a5',
                        fontSize: '15px',
                        fontWeight: '500',
                        animation: 'slideDown 0.4s ease',
                        width: '100%'
                    }}>
                        <FiAlertCircle size={22} style={{ flexShrink: 0 }} />
                        <span style={{ flex: 1 }}>{error}</span>
                        <button 
                            onClick={() => setError("")}
                            style={{
                                background: 'none',
                                border: 'none',
                                color: '#fca5a5',
                                cursor: 'pointer',
                                fontSize: '18px',
                                padding: '4px',
                                display: 'flex',
                                alignItems: 'center',
                                justifyContent: 'center',
                                borderRadius: '6px',
                                transition: 'all 0.2s'
                            }}
                            onMouseEnter={(e) => { e.target.style.background = 'rgba(239, 68, 68, 0.2)'; }}
                            onMouseLeave={(e) => { e.target.style.background = 'transparent'; }}
                        >
                            <FiX size={20} />
                        </button>
                    </div>
                )}

                {success && (
                    <div className="notification success" style={{
                        display: 'flex',
                        alignItems: 'center',
                        gap: '12px',
                        padding: '16px 20px',
                        borderRadius: '12px',
                        marginBottom: '24px',
                        background: 'rgba(52, 211, 153, 0.15)',
                        border: '1px solid rgba(52, 211, 153, 0.3)',
                        color: '#6ee7b7',
                        fontSize: '15px',
                        fontWeight: '500',
                        animation: 'slideDown 0.4s ease',
                        width: '100%'
                    }}>
                        <FiGrid size={22} style={{ flexShrink: 0 }} />
                        <span style={{ flex: 1 }}>{success}</span>
                        <button 
                            onClick={() => setSuccess("")}
                            style={{
                                background: 'none',
                                border: 'none',
                                color: '#6ee7b7',
                                cursor: 'pointer',
                                fontSize: '18px',
                                padding: '4px',
                                display: 'flex',
                                alignItems: 'center',
                                justifyContent: 'center',
                                borderRadius: '6px',
                                transition: 'all 0.2s'
                            }}
                            onMouseEnter={(e) => { e.target.style.background = 'rgba(52, 211, 153, 0.2)'; }}
                            onMouseLeave={(e) => { e.target.style.background = 'transparent'; }}
                        >
                            <FiX size={20} />
                        </button>
                    </div>
                )}

                {/* Show Workspace Form */}
                {!showPapers && !showDocuments && !showReader && !showDocumentViewer && (
                    <div className="form-card">
                        <div className="form-header">
                            <h2>
                                {editingId ? (
                                    <><FiEdit2 className="icon" /> Update Workspace</>
                                ) : (
                                    <><FiPlus className="icon" /> Create New Workspace</>
                                )}
                            </h2>
                            {editingId && (
                                <button className="cancel-btn" onClick={cancelEdit}>
                                    <FiX /> Cancel
                                </button>
                            )}
                        </div>

                        <form onSubmit={handleSubmit}>
                            <div className="form-group">
                                <label>Workspace Name <span className="required">*</span></label>
                                <input
                                    type="text"
                                    name="name"
                                    placeholder="Enter workspace name"
                                    value={formData.name}
                                    onChange={handleChange}
                                    required
                                />
                                <small className="helper-text">Workspace names must be unique for your account</small>
                            </div>

                            <div className="form-group">
                                <label>Description <span className="required">*</span></label>
                                <textarea
                                    name="description"
                                    placeholder="Enter workspace description"
                                    value={formData.description}
                                    onChange={handleChange}
                                    required
                                    rows="3"
                                />
                            </div>

                            <button type="submit" className="submit-btn" disabled={loading}>
                                <span className="btn-content">
                                    {loading ? (
                                        <><span className="spinner"></span> Saving...</>
                                    ) : editingId ? (
                                        "Update Workspace"
                                    ) : (
                                        "Create Workspace"
                                    )}
                                </span>
                            </button>
                        </form>
                    </div>
                )}

                {/* Paper Reader View */}
                {showReader && selectedPaper && selectedWorkspaceId && (
                    <PaperReader 
                        paper={selectedPaper}
                        workspaceId={selectedWorkspaceId}
                        onBack={handleBackFromReader}
                    />
                )}

                {/* Document Viewer View */}
                {showDocumentViewer && selectedDocument && selectedWorkspaceId && (
                    <DocumentViewer 
                        document={selectedDocument}
                        workspaceId={selectedWorkspaceId}
                        onBack={handleBackFromDocumentViewer}
                    />
                )}

                {/* Paper Management View */}
                {showPapers && selectedWorkspaceId && !showReader && !showDocumentViewer && (
                    <>
                        <div className="workspace-nav">
                            <button 
                                className={`nav-btn ${showPapers ? 'active' : ''}`}
                                onClick={() => { setShowPapers(true); setShowDocuments(false); }}
                            >
                                <FiBook /> Papers
                            </button>
                            <button 
                                className={`nav-btn ${showDocuments ? 'active' : ''}`}
                                onClick={() => { setShowPapers(false); setShowDocuments(true); }}
                            >
                                <FiFileText /> Documents
                            </button>
                            <button
                                className={`nav-btn ${selectedWorkspace?.share_token ? 'active' : ''}`}
                                onClick={() => setShowShare(true)}
                                title="Share a read-only link to this workspace"
                            >
                                <FiShare2 /> {selectedWorkspace?.share_token ? 'Shared' : 'Share'}
                            </button>
                            <button 
                                className="nav-btn back"
                                onClick={handleBackToWorkspaces}
                            >
                                Back to Workspaces
                            </button>
                        </div>

                        {showShare && selectedWorkspace && (
                            <ShareDialog
                                workspace={{ ...selectedWorkspace, _id: selectedWorkspaceId }}
                                onClose={() => setShowShare(false)}
                                onChanged={() => getWorkspace(selectedWorkspaceId).then(setSelectedWorkspace).catch(() => {})}
                            />
                        )}

                        <PaperDashboard 
                            workspaceId={selectedWorkspaceId} 
                            paperCount={selectedWorkspace?.papers?.length || 0}
                            onTopicClick={handleTopicClick}
                        />

                        <PaperUpload 
                            workspaceId={selectedWorkspaceId} 
                            onUploadComplete={handlePaperUploadComplete}
                        />

                        <PaperSearch workspaceId={selectedWorkspaceId} onPaperOpen={handleTopicClick} />

                        <PaperList 
                            papers={selectedWorkspace?.papers || []} 
                            workspaceId={selectedWorkspaceId}
                            workspaceName={selectedWorkspace?.name}
                            onPaperDeleted={handlePaperDeleted}
                            onPaperClick={handlePaperClick}
                        />
                    </>
                )}

                {/* Document Management View */}
                {showDocuments && selectedWorkspaceId && !showReader && !showDocumentViewer && (
                    <>
                        <div className="workspace-nav">
                            <button 
                                className={`nav-btn ${showPapers ? 'active' : ''}`}
                                onClick={() => { setShowPapers(true); setShowDocuments(false); }}
                            >
                                <FiBook /> Papers
                            </button>
                            <button 
                                className={`nav-btn ${showDocuments ? 'active' : ''}`}
                                onClick={() => { setShowPapers(false); setShowDocuments(true); }}
                            >
                                <FiFileText /> Documents
                            </button>
                            <button 
                                className="nav-btn back"
                                onClick={handleBackToWorkspaces}
                            >
                                Back to Workspaces
                            </button>
                        </div>

                        <DocumentDashboard
                            workspaceId={selectedWorkspaceId}
                            documentCount={selectedWorkspace?.documents?.length || 0}
                        />

                        <DocumentUpload 
                            workspaceId={selectedWorkspaceId} 
                            onUploadComplete={handleDocumentUploadComplete}
                        />

                        <DocumentList 
                            documents={selectedWorkspace?.documents || []} 
                            workspaceId={selectedWorkspaceId}
                            onDocumentDeleted={handleDocumentDeleted}
                            onDocumentClick={handleDocumentClick}
                        />
                    </>
                )}

                {/* Workspace List */}
                {!showPapers && !showDocuments && !showReader && !showDocumentViewer && (
                    <div className="workspace-list">
                        <div className="list-header">
                            <h2>All Workspaces</h2>
                            <span className="workspace-count">{workspaces.length} workspaces</span>
                        </div>

                        {workspaces.length === 0 ? (
                            <div className="empty-state">
                                <div className="empty-icon"><FiFolder size={48} /></div>
                                <h3>Welcome! Start in three steps</h3>
                                <ol className="first-steps">
                                    <li><strong>Create a workspace</strong> above, one per thesis, course or project.</li>
                                    <li><strong>Add papers:</strong> open it, then search arXiv or upload PDFs.</li>
                                    <li><strong>Read and take notes:</strong> your page is saved, and notes can be exported.</li>
                                </ol>
                                <a className="demo-link" href="#/shared/demo">Or look at an example workspace first →</a>
                            </div>
                        ) : (
                            <div className="workspace-grid">
                                {workspaces.map((workspace) => (
                                    <div 
                                        key={workspace._id} 
                                        className="workspace-card"
                                        style={{ cursor: 'pointer' }}
                                        onClick={() => handleWorkspaceClick(workspace)}
                                    >
                                        <div className="card-header">
                                            <div className="card-icon">
                                                {workspace.name.charAt(0).toUpperCase()}
                                            </div>
                                            <div className="card-actions">
                                                <button
                                                    className="action-btn edit"
                                                    onClick={(e) => {
                                                        e.stopPropagation();
                                                        handleEdit(workspace);
                                                    }}
                                                    title="Edit"
                                                >
                                                    <FiEdit2 size={16} />
                                                </button>
                                                <button
                                                    className="action-btn delete"
                                                    onClick={(e) => {
                                                        e.stopPropagation();
                                                        handleDelete(workspace._id);
                                                    }}
                                                    title="Delete"
                                                >
                                                    <FiTrash2 size={16} />
                                                </button>
                                            </div>
                                        </div>

                                        <div className="card-body">
                                            <h3>{workspace.name}</h3>
                                            <p>{workspace.description}</p>
                                            <small style={{ color: '#64748b', fontSize: '12px' }}>
                                                📄 Papers: {workspace.papers?.length || 0} &nbsp;|&nbsp; 📁 Documents: {workspace.documents?.length || 0}
                                            </small>
                                        </div>

                                    </div>
                                ))}
                            </div>
                        )}
                    </div>
                )}
            </div>
        </div>
    );
}

export default WorkspaceManager;