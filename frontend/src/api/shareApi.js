import api from "./client";

export const shareWorkspace = async (workspaceId) =>
    (await api.post(`/workspaces/${workspaceId}/share`)).data;

export const stopSharing = async (workspaceId) =>
    (await api.delete(`/workspaces/${workspaceId}/share`)).data;

export const getShared = async (token) =>
    (await api.get(`/shared/${encodeURIComponent(token)}`)).data;

export const sharedPdfUrl = (token, paperId) =>
    `${import.meta.env.VITE_API_URL}/shared/${encodeURIComponent(token)}/papers/${encodeURIComponent(paperId)}`;

// The page address someone opens to see a shared workspace, no account needed
export const shareLink = (token) =>
    `${window.location.origin}${import.meta.env.BASE_URL}#/shared/${token}`;

// The token in the current address, if it is a shared-workspace link
export const sharedTokenFromUrl = () => {
    const match = window.location.hash.match(/^#\/shared\/([A-Za-z0-9_-]+)/);
    return match ? match[1] : null;
};
