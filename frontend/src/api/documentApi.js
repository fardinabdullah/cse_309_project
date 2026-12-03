import api from "./client";

export const uploadDocument = async (workspaceId, file) => {
    const data = new FormData();
    data.append("file", file);
    data.append("workspace_id", workspaceId);
    return (await api.post("/documents/upload", data)).data;
};

export const bulkUploadDocuments = async (workspaceId, files) => {
    const data = new FormData();
    files.forEach((file) => data.append("files", file));
    data.append("workspace_id", workspaceId);
    return (await api.post("/documents/upload/bulk", data)).data;
};

export const getDocumentFile = async (workspaceId, documentId) =>
    (await api.get(`/documents/view/${documentId}`, {
        params: { workspace_id: workspaceId },
        responseType: "blob",
    })).data;

export const deleteDocument = async (workspaceId, documentId) =>
    (await api.delete(`/documents/${documentId}`, { params: { workspace_id: workspaceId } })).data;

export const getDocumentDashboard = async (workspaceId) =>
    (await api.get(`/documents/dashboard/${workspaceId}`)).data;
