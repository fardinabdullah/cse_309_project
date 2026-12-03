import api from "./client";

export const signup = async (user) => (await api.post("/auth/signup", user)).data;

export const login = async (credentials) => {
    const { data } = await api.post("/auth/login", credentials);
    localStorage.setItem("token", data.access_token);
    return data;
};
