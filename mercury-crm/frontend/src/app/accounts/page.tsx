'use client'

import React, { useState } from "react";
import { Plus, User, Shield, Activity, Search, Filter } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import {
    Select,
    SelectContent,
    SelectItem,
    SelectTrigger,
    SelectValue,
} from "@/components/ui/select";
// API
import { useQuery } from "@tanstack/react-query";
import { getAccounts, Account } from "@/lib/api";

export default function AccountsPage() {
    const { data: accounts = [], isLoading } = useQuery({
        queryKey: ["accounts"],
        queryFn: getAccounts
    });

    const getStatusVariant = (status: string) => {
        switch (status) {
            case "active": return "default"; // or green custom
            case "warming_up": return "secondary"; // yellow/blue
            case "banned": return "destructive";
            default: return "outline";
        }
    };

    return (
        <div className="space-y-6">
            <div className="flex justify-between items-center">
                <div>
                    <h1 className="text-3xl font-bold tracking-tight">Accounts</h1>
                    <p className="text-muted-foreground mt-2">
                        Manage your Instagram accounts and assign them to proxies.
                    </p>
                </div>
                <Button>
                    <Plus className="mr-2 h-4 w-4" /> Add Account
                </Button>
            </div>

            {/* Filters */}
            <div className="flex gap-4 items-center">
                <div className="relative flex-1 max-w-sm">
                    <Search className="absolute left-2 top-2.5 h-4 w-4 text-muted-foreground" />
                    <Input placeholder="Search accounts..." className="pl-8" />
                </div>
                <Select>
                    <SelectTrigger className="w-[180px]">
                        <SelectValue placeholder="Status" />
                    </SelectTrigger>
                    <SelectContent>
                        <SelectItem value="all">All Status</SelectItem>
                        <SelectItem value="active">Active</SelectItem>
                        <SelectItem value="warming">Warming Up</SelectItem>
                        <SelectItem value="banned">Banned</SelectItem>
                    </SelectContent>
                </Select>
            </div>

            {/* Accounts List */}
            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
                {isLoading && <div>Loading accounts...</div>}

                {accounts.map((account) => (
                    <Card key={account.id} className="hover:shadow-md transition-shadow">
                        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                            <CardTitle className="text-sm font-medium truncate">
                                {account.username}
                            </CardTitle>
                            <Badge variant={getStatusVariant(account.status) as any}>
                                {account.status}
                            </Badge>
                        </CardHeader>
                        <CardContent>
                            <div className="mt-2 space-y-2">
                                <div className="flex justify-between text-sm">
                                    <span className="text-muted-foreground">Health Score</span>
                                    <span className={account.health_score > 80 ? "text-green-600 font-medium" : "text-yellow-600"}>
                                        {account.health_score}%
                                    </span>
                                </div>
                                <div className="flex justify-between text-sm">
                                    <span className="text-muted-foreground">Warmup</span>
                                    <span>{account.is_warmed_up ? "✅ Complete" : "🔥 In Progress"}</span>
                                </div>
                                <div className="flex justify-between text-sm items-center">
                                    <span className="text-muted-foreground">Proxy</span>
                                    <Badge variant="outline" className="text-xs font-normal">
                                        {account.proxy_id ? "Assigned" : "None"}
                                    </Badge>
                                </div>
                            </div>
                            <div className="mt-4 flex gap-2">
                                <Button variant="outline" size="sm" className="w-full">
                                    Details
                                </Button>
                                <Button variant="secondary" size="sm" className="w-full">
                                    Logs
                                </Button>
                            </div>
                        </CardContent>
                    </Card>
                ))}
            </div>

            {!isLoading && accounts.length === 0 && (
                <div className="text-center py-10 text-muted-foreground">
                    No accounts found. Add one to get started.
                </div>
            )}
        </div>
    );
}
