/**
 * Type definitions and interfaces for the application
 */

// ===========================================
// ENUMS
// ===========================================

export type Platform = 'LINKEDIN' | 'INSTAGRAM';
export type Status = 'DRAFT' | 'RUNNING' | 'PAUSED' | 'COMPLETED';
export type LeadStatus = 'PENDING' | 'CONNECTED' | 'REPLIED' | 'FAILED';

// ===========================================
// USER TYPES
// ===========================================

export interface User {
    id: string;
    email: string;
    name: string | null;
    createdAt: Date;
    updatedAt: Date;
}

// ===========================================
// CAMPAIGN TYPES
// ===========================================

export interface Campaign {
    id: string;
    name: string;
    platform: Platform;
    status: Status;
    userId: string;
    createdAt: Date;
    updatedAt: Date;
    sequence?: Step[];
    leads?: Lead[];
}

export interface CreateCampaignInput {
    name: string;
    platform: Platform;
    sequence: CreateStepInput[];
}

export interface UpdateCampaignInput {
    name?: string;
    status?: Status;
    sequence?: CreateStepInput[];
}

// ===========================================
// STEP TYPES (Message Sequence)
// ===========================================

export interface Step {
    id: string;
    order: number;
    message: string;
    delay: number; // Hours
    campaignId: string;
}

export interface CreateStepInput {
    order: number;
    message: string;
    delay: number;
}

// ===========================================
// LEAD TYPES
// ===========================================

export interface Lead {
    id: string;
    profileUrl: string;
    name: string;
    status: LeadStatus;
    campaignId: string;
    createdAt: Date;
    updatedAt: Date;
}

export interface CreateLeadInput {
    profileUrl: string;
    name: string;
}

export interface UpdateLeadInput {
    name?: string;
    status?: LeadStatus;
}

// ===========================================
// API RESPONSE TYPES
// ===========================================

export interface ApiResponse<T = any> {
    success: boolean;
    data?: T;
    error?: {
        message: string;
        details?: any;
    };
}

// ===========================================
// QUEUE JOB TYPES
// ===========================================

export interface OutreachJobData {
    campaignId: string;
    leadId: string;
    stepOrder: number;
    platform: Platform;
    message: string;
}
