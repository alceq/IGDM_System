import axios from "axios";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

const api = axios.create({
    baseURL: API_URL,
    headers: {
        "Content-Type": "application/json",
    },
});

// Types
export interface Proxy {
    id: string;
    host: string;
    port: number;
    username?: string;
    provider?: string;
    proxy_type: "residential" | "datacenter" | "mobile";
    location_country?: string;
    status: "active" | "degraded" | "critical" | "offline";
    health_score: number;
    latency_ms: number;
}

export interface Account {
    id: string;
    username: string;
    status: string;
    is_warmed_up: boolean;
    health_score: number;
    proxy_id?: string;
}

export interface Campaign {
    id: string;
    name: string;
    status: "draft" | "active" | "paused" | "completed";
    sent_count: number;
    reply_count: number;
    total_leads: number;
}

// Endpoints
export const getAccounts = async (): Promise<Account[]> => {
    const response = await api.get("/accounts");
    return response.data;
};

export const getProxies = async (): Promise<Proxy[]> => {
    const response = await api.get("/proxies");
    return response.data;
};

export const createProxy = async (data: Omit<Proxy, "id" | "status" | "health_score" | "latency_ms">) => {
    const response = await api.post("/proxies", data);
    return response.data;
};

export const getCampaigns = async (): Promise<Campaign[]> => {
    const response = await api.get("/campaigns");
    return response.data;
};

export const createCampaign = async (data: { name: string; template_message: string; daily_limit: number }) => {
    const response = await api.post("/campaigns", data);
    return response.data;
};

export default api;
