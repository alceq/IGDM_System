'use client'

import React, { useState } from "react";
import { Plus, Play, Pause, BarChart2, MoreVertical } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { useQuery } from "@tanstack/react-query";
import { getCampaigns, createCampaign } from "@/lib/api";

export default function CampaignsPage() {
    const { data: campaigns = [], isLoading } = useQuery({
        queryKey: ["campaigns"],
        queryFn: getCampaigns
    });

    const getStatusColor = (status: string) => {
        switch (status) {
            case "active": return "bg-green-100 text-green-800";
            case "paused": return "bg-yellow-100 text-yellow-800";
            case "completed": return "bg-blue-100 text-blue-800";
            default: return "bg-gray-100 text-gray-800";
        }
    };

    return (
        <div className="space-y-6">
            <div className="flex justify-between items-center">
                <div>
                    <h1 className="text-3xl font-bold tracking-tight">Campaigns</h1>
                    <p className="text-muted-foreground mt-2">
                        Manage your outreach campaigns and track performance.
                    </p>
                </div>
                <Button>
                    <Plus className="mr-2 h-4 w-4" /> New Campaign
                </Button>
            </div>

            {/* Campaign List */}
            <div className="space-y-4">
                {isLoading && <div>Loading campaigns...</div>}

                {campaigns.map((campaign) => (
                    <Card key={campaign.id} className="overflow-hidden">
                        <CardHeader className="bg-muted/30 pb-3">
                            <div className="flex justify-between items-center">
                                <div className="space-y-1">
                                    <div className="flex items-center gap-2">
                                        <CardTitle className="text-lg">{campaign.name}</CardTitle>
                                        <Badge className={getStatusColor(campaign.status) + " border-0"}>
                                            {campaign.status.toUpperCase()}
                                        </Badge>
                                    </div>
                                    <CardDescription>Created just now</CardDescription>
                                </div>
                                <div className="flex gap-2">
                                    {campaign.status === "active" ? (
                                        <Button variant="ghost" size="icon">
                                            <Pause className="h-4 w-4" />
                                        </Button>
                                    ) : (
                                        <Button variant="ghost" size="icon">
                                            <Play className="h-4 w-4" />
                                        </Button>
                                    )}
                                    <Button variant="ghost" size="icon">
                                        <MoreVertical className="h-4 w-4" />
                                    </Button>
                                </div>
                            </div>
                        </CardHeader>
                        <CardContent className="pt-4">
                            <div className="grid grid-cols-3 gap-4 text-center">
                                <div>
                                    <div className="text-2xl font-bold">{campaign.sent_count}</div>
                                    <div className="text-xs text-muted-foreground uppercase tracking-wide">Sent</div>
                                </div>
                                <div>
                                    <div className="text-2xl font-bold">{campaign.reply_count}</div>
                                    <div className="text-xs text-muted-foreground uppercase tracking-wide">Replies</div>
                                </div>
                                <div>
                                    <div className="text-2xl font-bold">
                                        {campaign.sent_count > 0
                                            ? Math.round((campaign.reply_count / campaign.sent_count) * 100)
                                            : 0}%
                                    </div>
                                    <div className="text-xs text-muted-foreground uppercase tracking-wide">Rate</div>
                                </div>
                            </div>

                            {/* Progress Bar */}
                            <div className="mt-4">
                                <div className="flex justify-between text-xs mb-1">
                                    <span>Progress</span>
                                    <span>{campaign.sent_count} / {campaign.total_leads} Leads</span>
                                </div>
                                <div className="w-full bg-gray-200 rounded-full h-2">
                                    <div
                                        className="bg-blue-600 h-2 rounded-full"
                                        style={{ width: `${(campaign.sent_count / Math.max(campaign.total_leads, 1)) * 100}%` }}
                                    />
                                </div>
                            </div>
                        </CardContent>
                    </Card>
                ))}

                {!isLoading && campaigns.length === 0 && (
                    <div className="text-center py-12 border-2 border-dashed rounded-lg">
                        <BarChart2 className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
                        <h3 className="text-lg font-medium">No campaigns yet</h3>
                        <p className="text-muted-foreground mb-4">Create your first campaign to start outreach.</p>
                        <Button variant="outline">Create Campaign</Button>
                    </div>
                )}
            </div>
        </div>
    );
}
