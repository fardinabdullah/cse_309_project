import api from "./client";

const form = (fields) => {
    const data = new FormData();
    fields.forEach(([name, value]) => data.append(name, value));
    return data;
};

export const uploadPaper = async (workspaceId, file) =>
    (await api.post("/papers/upload", form([["file", file], ["workspace_id", workspaceId]]))).data;

export const bulkUploadPapers = async (workspaceId, files) =>
    (await api.post("/papers/upload/bulk", form([
        ...files.map((file) => ["files", file]),
        ["workspace_id", workspaceId],
    ]))).data;

export const importFromDOI = async (workspaceId, doi) =>
    (await api.post("/papers/import/doi", form([["doi", doi], ["workspace_id", workspaceId]]))).data;

export const searchPapers = async (workspaceId, query) =>
    (await api.get("/papers/search", { params: { query, workspace_id: workspaceId } })).data;

export const getPaperDashboard = async (workspaceId) =>
    (await api.get(`/papers/dashboard/${workspaceId}`)).data;

export const deletePaper = async (workspaceId, paperId) =>
    (await api.delete(`/papers/${paperId}`, { params: { workspace_id: workspaceId } })).data;

export const getPaperFile = async (workspaceId, paperId) =>
    (await api.get(`/papers/view/${paperId}`, {
        params: { workspace_id: workspaceId },
        responseType: "blob",
    })).data;

export const getProgress = async (workspaceId, paperId) =>
    (await api.get(`/reading/progress/${paperId}`, { params: { workspace_id: workspaceId } })).data;

export const saveProgress = async (workspaceId, paperId, page) =>
    (await api.post("/reading/progress", null, {
        params: { paper_id: paperId, workspace_id: workspaceId, page },
    })).data;

export const searchInPaper = async (workspaceId, paperId, query) =>
    (await api.get(`/reading/search/${paperId}`, {
        params: { query, workspace_id: workspaceId },
    })).data;

export const getTopics = async (workspaceId) =>
    (await api.get("/topics/all", { params: { workspace_id: workspaceId } })).data;

export const rateTopic = async (workspaceId, paperId, topic, category) =>
    (await api.post("/topics/add", null, {
        params: { topic, category, paper_id: paperId, workspace_id: workspaceId },
    })).data;

export const importFromArxiv = async (workspaceId, arxivId) =>
    (await api.post("/papers/import/arxiv", form([["arxiv_id", arxivId], ["workspace_id", workspaceId]]))).data;

export const updatePaper = async (workspaceId, paperId, changes) =>
    (await api.patch(`/papers/${paperId}`, changes, { params: { workspace_id: workspaceId } })).data;

export const addNote = async (workspaceId, paperId, text, page) =>
    (await api.post(`/papers/${paperId}/notes`, { text, page }, { params: { workspace_id: workspaceId } })).data;

export const deleteNote = async (workspaceId, paperId, noteId) =>
    (await api.delete(`/papers/${paperId}/notes/${noteId}`, { params: { workspace_id: workspaceId } })).data;

export const searchArxiv = async (workspaceId, query) =>
    (await api.get("/papers/arxiv/search", { params: { query, workspace_id: workspaceId } })).data;
