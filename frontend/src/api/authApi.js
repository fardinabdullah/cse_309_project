import api from "./client";

export const signup = async (user) => (await api.post("/auth/signup", user)).data;

export const login = async (credentials) => {
    const { data } = await api.post("/auth/login", credentials);
    localStorage.setItem("token", data.access_token);
    return data;
};

export const getMe = async () => (await api.get("/auth/me")).data;

export const changePassword = async (currentPassword, newPassword) =>
    (await api.post("/auth/change-password", {
        current_password: currentPassword,
        new_password: newPassword,
    })).data;

export const deleteAccount = async (password) =>
    (await api.post("/auth/delete-account", { password })).data;
