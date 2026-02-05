'use client'

import React, { useState } from "react";
import { Plus, Shield, Wifi, Activity, MapPin, Zap } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { ProxyHealthMonitor } from "@/components/proxy-health-monitor";
import { AddProxyDialog } from "@/components/add-proxy-dialog";
// API Integration
import { useQuery } from "@tanstack/react-query";
import { getProxies, Proxy } from "@/lib/api";

export default function ProxiesPage() {
    // Fetch Proxies
    const { data: proxies = [], isLoading, error, refetch } = useQuery({
        queryKey: ["proxies"],
        queryFn: getProxies
    });

    const getStatusColor = (status: string) => {
        switch (status) {
            case "active": return "bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-300";
            case "degraded": return "bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-300";
            case "critical": return "bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-300";
            default: return "bg-gray-100 text-gray-800 dark:bg-gray-800 dark:text-gray-300";
        }
    };

    const getHealthColor = (score: number) => {
        if (score >= 80) return 'text-green-600'
        if (score >= 60) return 'text-yellow-600'
        if (score >= 40) return 'text-orange-600'
        return 'text-red-600'
    }

    return (
        <div className="space-y-6">
            <div className="flex justify-between items-center">
                <div>
                    <h1 className="text-3xl font-bold tracking-tight">Proxy Management</h1>
                    <p className="text-muted-foreground mt-2">
                        Monitor health, latency, and rotation status of your residential proxies.
                    </p>
                </div>
                <div className="flex gap-2">
                    <Button variant="outline">Import List</Button>
                    <AddProxyDialog onProxyAdded={() => refetch()} />
                </div>
            </div>

            {/* Health Monitor Chart */}
            <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-7">
                <div className="col-span-4">
                    <ProxyHealthMonitor proxies={proxies} />
                </div>

                {/* Aggregate Stats */}
                <div className="col-span-3 grid gap-6">
                    <Card>
                        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                            <CardTitle className="text-sm font-medium">Total Proxies</CardTitle>
                            <Shield className="h-4 w-4 text-muted-foreground" />
                        </CardHeader>
                        <CardContent>
                            <div className="text-2xl font-bold">{proxies.length}</div>
                            <p className="text-xs text-muted-foreground">+2 added this week</p>
                        </CardContent>
                    </Card>
                    <Card>
                        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                            <CardTitle className="text-sm font-medium">Avg Latency</CardTitle>
                            <Wifi className="h-4 w-4 text-muted-foreground" />
                        </CardHeader>
                        <CardContent>
                            <div className="text-2xl font-bold">
                                {proxies.length > 0
                                    ? Math.round(proxies.reduce((acc, p) => acc + p.latency_ms, 0) / proxies.length)
                                    : 0} ms
                            </div>
                            <p className="text-xs text-muted-foreground text-green-500">-12ms improvement</p>
                        </CardContent>
                    </Card>
                </div>
            </div>

            {/* Proxy List */}
            <Card>
                <CardHeader>
                    <CardTitle>Active Proxies</CardTitle>
                </CardHeader>
                <CardContent>
                    {isLoading ? (
                        <div className="text-center py-4">Loading proxies...</div>
                    ) : error ? (
                        <div className="text-center py-4 text-red-500">Failed to load proxies. Is backend running?</div>
                    ) : (
                        <div className="space-y-4">
                            {proxies.map((proxy) => (
                                <div key={proxy.id} className="flex items-center justify-between p-4 border rounded-lg bg-card hover:bg-accent/50 transition-colors">
                                    <div className="flex items-center gap-4">
                                        <div className={`p-2 rounded-full ${getStatusColor(proxy.status)}`}>
                                            <Wifi className="h-4 w-4" />
                                        </div>
                                        <div>
                                            <div className="font-medium flex items-center gap-2">
                                                {proxy.host}:{proxy.port}
                                                <Badge variant="outline" className="text-xs">
                                                    {proxy.location_country || "US"}
                                                </Badge>
                                            </div>
                                            <div className="text-sm text-muted-foreground flex items-center gap-2">
                                                <span>{proxy.provider || "Unknown Provider"}</span>
                                                <span>•</span>
                                                <span>{proxy.proxy_type}</span>
                                            </div>
                                        </div>
                                    </div>

                                    <div className="flex items-center gap-6">
                                        <div className="text-right">
                                            <div className="text-sm font-medium">{proxy.latency_ms} ms</div>
                                            <div className="text-xs text-muted-foreground">Latency</div>
                                        </div>
                                        <div className="text-right">
                                            <div className="text-sm font-medium">{proxy.health_score}%</div>
                                            <div className="text-xs text-muted-foreground">Health</div>
                                        </div>
                                        <Badge className={`${getStatusColor(proxy.status)} border-0`}>
                                            {proxy.status.toUpperCase()}
                                        </Badge>
                                        <Button variant="ghost" size="sm">Edit</Button>
                                    </div>
                                </div>
                            ))}

                            {proxies.length === 0 && (
                                <div className="text-center py-8 text-muted-foreground">
                                    No proxies found. Add one to get started.
                                </div>
                            )}
                        </div>
                    )}
                </CardContent>
            </Card>
        </div>
    );
}
