'use client'

import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts'

interface Proxy {
    id: string
    host: string
    health_score: number
    latency_ms: number
}

export function ProxyHealthMonitor({ proxies }: { proxies: Proxy[] }) {
    // Mock historical data (in production this would come from API)
    const historicalData = Array.from({ length: 24 }, (_, i) => ({
        hour: `${i}:00`,
        avgHealth: 80 + Math.random() * 15,
        avgLatency: 200 + Math.random() * 100
    }))

    return (
        <div className="grid grid-cols-2 gap-6">
            <Card>
                <CardHeader>
                    <CardTitle>Health Score Trend (24h)</CardTitle>
                </CardHeader>
                <CardContent>
                    <ResponsiveContainer width="100%" height={300}>
                        <LineChart data={historicalData}>
                            <CartesianGrid strokeDasharray="3 3" />
                            <XAxis dataKey="hour" />
                            <YAxis domain={[0, 100]} />
                            <Tooltip />
                            <Line type="monotone" dataKey="avgHealth" stroke="#10b981" strokeWidth={2} />
                        </LineChart>
                    </ResponsiveContainer>
                </CardContent>
            </Card>

            <Card>
                <CardHeader>
                    <CardTitle>Latency Trend (24h)</CardTitle>
                </CardHeader>
                <CardContent>
                    <ResponsiveContainer width="100%" height={300}>
                        <LineChart data={historicalData}>
                            <CartesianGrid strokeDasharray="3 3" />
                            <XAxis dataKey="hour" />
                            <YAxis />
                            <Tooltip />
                            <Line type="monotone" dataKey="avgLatency" stroke="#3b82f6" strokeWidth={2} />
                        </LineChart>
                    </ResponsiveContainer>
                </CardContent>
            </Card>
        </div>
    )
}
