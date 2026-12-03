import api from "./client";

export const createWorkspace = async (data) => (await api.post("/workspaces/", data)).data;
export const getWorkspaces = async () => (await api.get("/workspaces/")).data;
export const getWorkspace = async (id) => (await api.get(`/workspaces/${id}`)).data;
export const updateWorkspace = async (id, data) => (await api.put(`/workspaces/${id}`, data)).data;
export const deleteWorkspace = async (id) => (await api.delete(`/workspaces/${id}`)).data;
