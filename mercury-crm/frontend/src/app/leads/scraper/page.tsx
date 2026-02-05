'use client'

import { useState } from 'react'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Input } from '@/components/ui/input'
import { Badge } from '@/components/ui/badge'
import { Switch } from '@/components/ui/switch'
import { Label } from '@/components/ui/label'
import { Loader2, Sparkles, Target, Search, Users, MapPin, Hash, Video, Eye } from 'lucide-react'
import { useToast } from "@/components/ui/use-toast"

export default function LeadScraperPage() {
    const [source, setSource] = useState('post_comments')
    const [target, setTarget] = useState('')
    const [maxLeads, setMaxLeads] = useState(500)
    const [autoScore, setAutoScore] = useState(true)
    const [loading, setLoading] = useState(false)
    const [result, setResult] = useState<any>(null)

    const { toast } = useToast()

    const handleScrape = async () => {
        if (!target) {
            toast({ title: "Target required", description: "Please enter a URL, hashtag, or username.", variant: "destructive" })
            return
        }

        setLoading(true)
        setResult(null)

        try {
            const response = await fetch('http://localhost:8000/api/v1/leads/scrape', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    source,
                    target,
                    max_leads: maxLeads,
                    auto_score: autoScore
                })
            })

            const data = await response.json()
            setResult(data)
            toast({
                title: "Scraping Started",
                description: `Analyzing ${maxLeads} potential leads from ${source}. This may take a few minutes.`
            })
        } catch (error) {
            toast({ title: "Error", description: "Failed to start scraping task.", variant: "destructive" })
            console.error(error)
        } finally {
            setLoading(false)
        }
    }

    const getSourceIcon = (src: string) => {
        switch (src) {
            case 'post_comments': return <Users className="w-4 h-4 mr-2" />
            case 'hashtag': return <Hash className="w-4 h-4 mr-2" />
            case 'location': return <MapPin className="w-4 h-4 mr-2" />
            case 'story_viewers': return <Eye className="w-4 h-4 mr-2" />
            case 'reel_engagers': return <Video className="w-4 h-4 mr-2" />
            default: return <Target className="w-4 h-4 mr-2" />
        }
    }

    return (
        <div className="p-8 space-y-8 max-w-5xl mx-auto">
            <div>
                <div className="flex items-center gap-3 mb-2">
                    <h1 className="text-3xl font-bold tracking-tight">Lead Intelligence</h1>
                    <Badge variant="secondary" className="gap-1">
                        <Sparkles className="w-3 h-3 text-yellow-500" />
                        AI Powered
                    </Badge>
                </div>
                <p className="text-muted-foreground text-lg">
                    Multi-source acquisition with predictive scoring engine.
                </p>
            </div>

            <div className="grid gap-8 md:grid-cols-3">
                {/* Configuration Panel */}
                <Card className="md:col-span-2 border-primary/20 shadow-lg">
                    <CardHeader>
                        <CardTitle className="flex items-center gap-2">
                            <Search className="w-5 h-5" />
                            Scrape Configuration
                        </CardTitle>
                        <CardDescription>
                            Define your target audience source and volume.
                        </CardDescription>
                    </CardHeader>
                    <CardContent className="space-y-6">
                        <div className="grid gap-4">
                            <div className="space-y-2">
                                <label className="text-sm font-medium">Source Type</label>
                                <Select value={source} onValueChange={setSource}>
                                    <SelectTrigger className="h-12">
                                        <SelectValue />
                                    </SelectTrigger>
                                    <SelectContent>
                                        <SelectItem value="post_comments">
                                            <div className="flex items-center"><Users className="mr-2 h-4 w-4" /> Post Comments</div>
                                        </SelectItem>
                                        <SelectItem value="post_likes">
                                            <div className="flex items-center"><Target className="mr-2 h-4 w-4" /> Post Likes (High Intent)</div>
                                        </SelectItem>
                                        <SelectItem value="hashtag">
                                            <div className="flex items-center"><Hash className="mr-2 h-4 w-4" /> Hashtag Users</div>
                                        </SelectItem>
                                        <SelectItem value="location">
                                            <div className="flex items-center"><MapPin className="mr-2 h-4 w-4" /> Location Check-ins</div>
                                        </SelectItem>
                                        <SelectItem value="competitor_followers">
                                            <div className="flex items-center"><Users className="mr-2 h-4 w-4" /> Competitor Followers</div>
                                        </SelectItem>
                                        <SelectItem value="story_viewers">
                                            <div className="flex items-center"><Eye className="mr-2 h-4 w-4" /> Story Viewers</div>
                                        </SelectItem>
                                        <SelectItem value="reel_engagers">
                                            <div className="flex items-center"><Video className="mr-2 h-4 w-4" /> Reel Engagers</div>
                                        </SelectItem>
                                    </SelectContent>
                                </Select>
                            </div>

                            <div className="space-y-2">
                                <label className="text-sm font-medium">Target Identifier</label>
                                <Input
                                    className="h-12"
                                    placeholder={source === 'hashtag' ? '#entrepreneur' : source === 'location' ? 'Miami Beach' : 'https://instagram.com/p/...'}
                                    value={target}
                                    onChange={(e) => setTarget(e.target.value)}
                                />
                                <p className="text-xs text-muted-foreground">
                                    {source.includes('url') ? 'Paste the full URL.' : 'Enter username, hashtag, or location name.'}
                                </p>
                            </div>

                            <div className="grid grid-cols-2 gap-4">
                                <div className="space-y-2">
                                    <label className="text-sm font-medium">Max Leads</label>
                                    <Input
                                        type="number"
                                        value={maxLeads}
                                        onChange={(e) => setMaxLeads(parseInt(e.target.value))}
                                    />
                                </div>

                                <div className="flex items-center space-x-2 border rounded-md p-3">
                                    <Switch id="auto-score" checked={autoScore} onCheckedChange={setAutoScore} />
                                    <div className="grid gap-1.5 leading-none">
                                        <Label htmlFor="auto-score" className="font-medium">AI Scoring</Label>
                                        <p className="text-xs text-muted-foreground">
                                            Analyze & score each profile
                                        </p>
                                    </div>
                                </div>
                            </div>
                        </div>

                        <Button
                            onClick={handleScrape}
                            className="w-full h-12 text-lg font-semibold bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-700 hover:to-indigo-700"
                            disabled={loading}
                        >
                            {loading ? (
                                <>
                                    <Loader2 className="mr-2 h-5 w-5 animate-spin" /> Starting Engine...
                                </>
                            ) : (
                                <>
                                    <Sparkles className="mr-2 h-5 w-5" /> Start Extraction
                                </>
                            )}
                        </Button>
                    </CardContent>
                </Card>

                {/* Info Panel */}
                <div className="space-y-6">
                    <Card className="bg-gradient-to-br from-indigo-50 to-blue-50 dark:from-indigo-950 dark:to-blue-900 border-none">
                        <CardHeader>
                            <CardTitle className="text-lg">AI Capabilities</CardTitle>
                        </CardHeader>
                        <CardContent className="space-y-4">
                            <div className="flex gap-3">
                                <div className="bg-white dark:bg-gray-800 p-2 rounded-lg shadow-sm h-fit">
                                    <Target className="w-5 h-5 text-indigo-500" />
                                </div>
                                <div>
                                    <h4 className="font-medium text-sm">Predictive Scoring</h4>
                                    <p className="text-xs text-muted-foreground mt-1">
                                        Claude AI analyzes 10+ data points to predict conversion probability (0-100).
                                    </p>
                                </div>
                            </div>

                            <div className="flex gap-3">
                                <div className="bg-white dark:bg-gray-800 p-2 rounded-lg shadow-sm h-fit">
                                    <Users className="w-5 h-5 text-blue-500" />
                                </div>
                                <div>
                                    <h4 className="font-medium text-sm">Bot Filtering</h4>
                                    <p className="text-xs text-muted-foreground mt-1">
                                        Automatically removes low-quality accounts and potential bots.
                                    </p>
                                </div>
                            </div>
                        </CardContent>
                    </Card>

                    {result && (
                        <Card className="border-green-200 bg-green-50 dark:bg-green-900/20 dark:border-green-900">
                            <CardContent className="pt-6">
                                <h3 className="font-semibold text-green-700 dark:text-green-300 flex items-center gap-2">
                                    Task Queued Successfully
                                </h3>
                                <p className="text-sm text-green-600 dark:text-green-400 mt-2">
                                    {result.message}
                                </p>
                                <p className="text-xs text-muted-foreground mt-4">
                                    You will receive a notification when the scrape is complete.
                                </p>
                            </CardContent>
                        </Card>
                    )}
                </div>
            </div>
        </div>
    )
}
