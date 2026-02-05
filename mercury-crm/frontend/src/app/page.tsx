export default function Home() {
    return (
        <div className="space-y-6">
            <h1 className="text-3xl font-bold">Dashboard</h1>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                <div className="p-6 bg-white rounded-lg shadow">
                    <h3 className="text-gray-500 text-sm font-medium">Active Accounts</h3>
                    <p className="text-3xl font-bold mt-2">12</p>
                </div>
                <div className="p-6 bg-white rounded-lg shadow">
                    <h3 className="text-gray-500 text-sm font-medium">Proxies Online</h3>
                    <p className="text-3xl font-bold mt-2 text-green-600">8/10</p>
                </div>
                <div className="p-6 bg-white rounded-lg shadow">
                    <h3 className="text-gray-500 text-sm font-medium">Messages Sent Today</h3>
                    <p className="text-3xl font-bold mt-2">1,420</p>
                </div>
            </div>
        </div>
    )
}
