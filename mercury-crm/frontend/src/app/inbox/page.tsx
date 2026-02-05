'use client'

import { useState, useEffect } from 'react'
import { Card, CardHeader, CardContent } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { ScrollArea } from '@/components/ui/scroll-area'
import { MessageSquare, Bot, User, Send, Clock, Inbox as InboxIcon } from 'lucide-react'
import { cn } from "@/lib/utils"
// Ensure these types are defined or use any for rapid prototyping then refine
// import { Conversation, Message } from "@/lib/types"

export default function InboxPage() {
    const [conversations, setConversations] = useState<any[]>([])
    const [selectedConversation, setSelectedConversation] = useState<any>(null)
    const [messages, setMessages] = useState<any[]>([])
    const [newMessage, setNewMessage] = useState('')
    const [loading, setLoading] = useState(true)

    useEffect(() => {
        fetchConversations()

        // Poll for new conversations every 10 seconds
        const intervalId = setInterval(fetchConversations, 10000)
        return () => clearInterval(intervalId)
    }, [])

    useEffect(() => {
        // Poll for new messages in selected conversation every 3 seconds
        if (!selectedConversation?.id) return

        const intervalId = setInterval(() => {
            selectConversation(selectedConversation.id, true) // Pass flag to skip loading state
        }, 3000)

        return () => clearInterval(intervalId)
    }, [selectedConversation?.id])

    const fetchConversations = async () => {
        try {
            const response = await fetch('http://localhost:8000/api/v1/inbox/conversations')
            if (response.ok) {
                const data = await response.json()
                setConversations(data)
            }
        } catch (e) {
            console.error("Failed to fetch conversations", e)
        } finally {
            setLoading(false)
        }
    }

    const selectConversation = async (convId: string, silent = false) => {
        try {
            const response = await fetch(`http://localhost:8000/api/v1/inbox/conversations/${convId}`)
            if (response.ok) {
                const data = await response.json()
                setSelectedConversation(data.conversation)
                setMessages(data.messages || [])
                // Also set lead data if available in response
                if (data.lead) {
                    setSelectedConversation((prev: any) => ({ ...prev, lead: data.lead }))
                }
            }
        } catch (e) {
            console.error("Failed to fetch details", e)
        }
    }

    const sendMessage = async () => {
        if (!newMessage.trim() || !selectedConversation) return

        try {
            // Optimistic update
            const tempMsg = {
                id: Date.now().toString(),
                content: newMessage,
                type: 'sent',
                created_at: new Date().toISOString()
            }
            setMessages([...messages, tempMsg])
            setNewMessage('')

            await fetch(`http://localhost:8000/api/v1/inbox/conversations/${selectedConversation.id}/reply?message=${encodeURIComponent(newMessage)}`, { // Using query param as defined in backend mockup
                method: 'POST'
            })

            // Re-fetch to confirm and get real ID/timestamp
            selectConversation(selectedConversation.id)
        } catch (e) {
            console.error("Failed to send", e)
        }
    }

    const toggleAutoReply = async (convId: string) => {
        if (!selectedConversation) return
        const newState = !selectedConversation.is_auto_reply_enabled

        // Optimistic
        setSelectedConversation({ ...selectedConversation, is_auto_reply_enabled: newState })

        try {
            await fetch(`http://localhost:8000/api/v1/inbox/conversations/${convId}/toggle-auto-reply?enabled=${newState}`, {
                method: 'POST'
            })
        } catch (e) {
            // Revert on fail
            setSelectedConversation({ ...selectedConversation, is_auto_reply_enabled: !newState })
        }
    }

    return (
        <div className="flex h-[calc(100vh-4rem)] border rounded-lg overflow-hidden bg-white dark:bg-gray-950">
            {/* Lista de conversaciones */}
            <div className="w-1/3 border-r flex flex-col">
                <div className="p-4 border-b bg-gray-50 dark:bg-gray-900">
                    <h2 className="text-xl font-bold flex items-center gap-2">
                        <InboxIcon className="w-5 h-5" />
                        Unified Inbox
                    </h2>
                    <Badge variant="secondary" className="mt-2 text-xs font-normal">
                        <Bot className="w-3 h-3 mr-1" /> AI Auto-Pilot Enabled
                    </Badge>
                </div>

                <ScrollArea className="flex-1">
                    {conversations.length === 0 && !loading && (
                        <div className="p-8 text-center text-gray-500">
                            No conversations yet.
                        </div>
                    )}

                    {conversations.map((conv) => (
                        <div
                            key={conv.id}
                            onClick={() => selectConversation(conv.id)}
                            className={cn(
                                "p-4 border-b cursor-pointer hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors",
                                selectedConversation?.id === conv.id ? "bg-blue-50 dark:bg-blue-900/20 shadow-inner" : ""
                            )}
                        >
                            <div className="flex items-center justify-between mb-1">
                                <div className="font-semibold text-sm truncate">
                                    @{conv.lead_username || conv.lead?.instagram_username || "unknown"}
                                </div>
                                {conv.is_auto_reply_enabled && <Bot className="w-3 h-3 text-blue-500" />}
                            </div>
                            <div className="text-xs text-muted-foreground truncate mb-2">
                                Last activity: {new Date(conv.last_message_at).toLocaleDateString()}
                            </div>
                            <div className="flex items-center gap-2">
                                <Badge variant={conv.status === 'unread' ? "default" : "outline"} className="text-[10px] h-5 px-1.5">
                                    {conv.status}
                                </Badge>
                                {conv.priority_score > 80 && (
                                    <Badge variant="destructive" className="text-[10px] h-5 px-1.5">High Priority</Badge>
                                )}
                            </div>
                        </div>
                    ))}
                </ScrollArea>
            </div>

            {/* Vista de mensajes */}
            <div className="w-2/3 flex flex-col bg-gray-50/50 dark:bg-gray-950">
                {selectedConversation ? (
                    <>
                        <div className="p-4 border-b bg-white dark:bg-gray-900 flex items-center justify-between shadow-sm">
                            <div>
                                <h3 className="font-bold text-lg">@{selectedConversation.lead_username || selectedConversation.lead?.instagram_username}</h3>
                                <p className="text-xs text-muted-foreground flex items-center gap-1">
                                    <span className="inline-block w-2 h-2 rounded-full bg-green-500"></span>
                                    Score: {selectedConversation.conversion_score}/100
                                </p>
                            </div>
                            <Button
                                variant={selectedConversation.is_auto_reply_enabled ? "default" : "outline"}
                                size="sm"
                                onClick={() => toggleAutoReply(selectedConversation.id)}
                                className="gap-2"
                            >
                                {selectedConversation.is_auto_reply_enabled ? (
                                    <><Bot className="w-4 h-4" /> Auto-Pilot ON</>
                                ) : (
                                    <><User className="w-4 h-4" /> Manual Mode</>
                                )}
                            </Button>
                        </div>

                        <ScrollArea className="flex-1 p-4">
                            <div className="space-y-4">
                                {messages.map((msg) => (
                                    <div
                                        key={msg.id}
                                        className={cn(
                                            "flex w-full",
                                            msg.type === 'received' ? 'justify-start' : 'justify-end'
                                        )}
                                    >
                                        <div
                                            className={cn(
                                                "max-w-[70%] p-3 rounded-2xl text-sm shadow-sm",
                                                msg.type === 'received'
                                                    ? 'bg-white dark:bg-gray-800 border rounded-tl-none'
                                                    : msg.type === 'auto_reply'
                                                        ? 'bg-indigo-50 dark:bg-indigo-900/30 border border-indigo-100 dark:border-indigo-800'
                                                        : 'bg-blue-600 text-white rounded-tr-none'
                                            )}
                                        >
                                            <div className="flex items-center gap-1.5 mb-1 opacity-70 text-[10px] font-medium uppercase tracking-wider">
                                                {msg.type === 'auto_reply' && <><Bot className="w-3 h-3" /> AI Assistant</>}
                                                {msg.type === 'sent' && <><User className="w-3 h-3" /> You</>}
                                                {msg.type === 'received' && <><User className="w-3 h-3" /> Lead</>}
                                            </div>
                                            <p className="leading-relaxed">{msg.content}</p>
                                            <div className="mt-1 text-[10px] opacity-50 text-right">
                                                {new Date(msg.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                                            </div>
                                        </div>
                                    </div>
                                ))}
                            </div>
                        </ScrollArea>

                        <div className="p-4 bg-white dark:bg-gray-900 border-t">
                            <div className="flex gap-2">
                                <Input
                                    placeholder="Type your message..."
                                    value={newMessage}
                                    onChange={(e) => setNewMessage(e.target.value)}
                                    onKeyDown={(e) => e.key === 'Enter' && sendMessage()}
                                    className="bg-gray-50 border-gray-200 dark:bg-gray-800 dark:border-gray-700"
                                />
                                <Button onClick={sendMessage} size="icon" className="shrink-0">
                                    <Send className="w-4 h-4" />
                                </Button>
                            </div>
                        </div>
                    </>
                ) : (
                    <div className="flex-1 flex flex-col items-center justify-center text-muted-foreground">
                        <div className="w-16 h-16 bg-gray-100 dark:bg-gray-800 rounded-full flex items-center justify-center mb-4">
                            <MessageSquare className="w-8 h-8 opacity-50" />
                        </div>
                        <p className="font-medium">Select a conversation to start chatting</p>
                    </div>
                )}
            </div>
        </div>
    )
}
