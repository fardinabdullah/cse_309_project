import api from "./client";

export const sendFeedback = async (kind, message, page) =>
    (await api.post("/feedback", { kind, message, page })).data;
