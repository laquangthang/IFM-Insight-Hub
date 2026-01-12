"use client"

import { useState, useEffect } from 'react'
import Link from 'next/link'
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { BackendStatus } from "@/components/backend-status"
import { Sidebar } from "@/components/sidebar"
import { Plus, Folder, Clock, TrendingUp, Lightbulb } from 'lucide-react'
import axios from 'axios'
import { useRouter } from 'next/navigation'
import { API_URL } from '@/lib/api'

export default function Dashboard() {
  const [projects, setProjects] = useState([]);
  const [newProjectName, setNewProjectName] = useState('');
  const router = useRouter();

  useEffect(() => {
    fetchProjects();
  }, []);

  const fetchProjects = async () => {
    try {
      const res = await axios.get(`${API_URL}/projects/`);
      setProjects(res.data);
    } catch (error) {
      console.error("Failed to fetch projects", error);
    }
  };

  const createProject = async () => {
    if (!newProjectName) return;
    try {
      const formData = new FormData();
      formData.append('name', newProjectName);
      await axios.post(`${API_URL}/projects/`, formData);
      setNewProjectName('');
      fetchProjects();
    } catch (error) {
      console.error("Failed to create project", error);
    }
  };

  // Calculate stats
  const totalFiles = projects.reduce((sum: number, p: any) => sum + (p.files?.length || 0), 0);
  const doneFiles = projects.reduce((sum: number, p: any) => 
    sum + (p.files?.filter((f: any) => f.status === 'done').length || 0), 0
  , 0);

  return (
    <div className="h-screen overflow-hidden flex bg-[#f6f7f8] dark:bg-[#14171e]">
      <Sidebar />
      <main className="flex-1 h-full overflow-y-auto">
        <div className="max-w-[1200px] mx-auto px-8 py-8 flex flex-col gap-8">
          <BackendStatus />
          
          {/* Page Header */}
          <header className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <h2 className="text-3xl font-bold text-slate-900 dark:text-white tracking-tight">
                Welcome back, Researcher
              </h2>
              <p className="text-slate-500 dark:text-slate-400 mt-1">
                Here's what's happening with your projects today.
              </p>
            </div>
            <Button 
              onClick={createProject}
              className="flex items-center gap-2 bg-[#0f1729] dark:bg-[#0f1729] hover:bg-slate-800 text-white px-5 py-2.5 rounded-lg shadow-sm transition-all active:scale-95"
            >
              <Plus className="h-5 w-5" />
              <span className="text-sm font-semibold">New Project</span>
            </Button>
          </header>

          {/* Stats Grid */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {/* Stat Card 1 */}
            <Card className="bg-white dark:bg-slate-800 p-6 rounded-xl border border-slate-200 dark:border-slate-700 shadow-sm">
              <div className="flex items-start justify-between mb-4">
                <div className="p-2 bg-orange-50 dark:bg-orange-900/20 text-orange-600 dark:text-orange-400 rounded-lg">
                  <Clock className="h-5 w-5" />
                </div>
                <span className="flex items-center text-xs font-medium text-emerald-600 dark:text-emerald-400 bg-emerald-50 dark:bg-emerald-900/20 px-2 py-1 rounded-full">
                  +12%
                  <TrendingUp className="h-3 w-3 ml-0.5" />
                </span>
              </div>
              <div>
                <p className="text-slate-500 dark:text-slate-400 text-sm font-medium">Total Projects</p>
                <h3 className="text-2xl font-bold text-slate-900 dark:text-white mt-1">{projects.length}</h3>
              </div>
            </Card>

            {/* Stat Card 2 */}
            <Card className="bg-white dark:bg-slate-800 p-6 rounded-xl border border-slate-200 dark:border-slate-700 shadow-sm">
              <div className="flex items-start justify-between mb-4">
                <div className="p-2 bg-orange-50 dark:bg-orange-900/20 text-orange-600 dark:text-orange-400 rounded-lg">
                  <Folder className="h-5 w-5" />
                </div>
                <span className="flex items-center text-xs font-medium text-emerald-600 dark:text-emerald-400 bg-emerald-50 dark:bg-emerald-900/20 px-2 py-1 rounded-full">
                  +{projects.length}
                  <TrendingUp className="h-3 w-3 ml-0.5" />
                </span>
              </div>
              <div>
                <p className="text-slate-500 dark:text-slate-400 text-sm font-medium">Total Files</p>
                <h3 className="text-2xl font-bold text-slate-900 dark:text-white mt-1">{totalFiles}</h3>
              </div>
            </Card>

            {/* Stat Card 3 */}
            <Card className="bg-white dark:bg-slate-800 p-6 rounded-xl border border-slate-200 dark:border-slate-700 shadow-sm">
              <div className="flex items-start justify-between mb-4">
                <div className="p-2 bg-orange-50 dark:bg-orange-900/20 text-orange-600 dark:text-orange-400 rounded-lg">
                  <Lightbulb className="h-5 w-5" />
                </div>
                <span className="flex items-center text-xs font-medium text-emerald-600 dark:text-emerald-400 bg-emerald-50 dark:bg-emerald-900/20 px-2 py-1 rounded-full">
                  {doneFiles > 0 ? `${Math.round((doneFiles/totalFiles)*100)}%` : '0%'}
                  <TrendingUp className="h-3 w-3 ml-0.5" />
                </span>
              </div>
              <div>
                <p className="text-slate-500 dark:text-slate-400 text-sm font-medium">Completed</p>
                <h3 className="text-2xl font-bold text-slate-900 dark:text-white mt-1">{doneFiles}</h3>
              </div>
            </Card>
          </div>

          {/* Create Project Card */}
          <Card className="bg-white dark:bg-slate-800 shadow-lg border-2 border-slate-200 dark:border-slate-700">
            <CardHeader>
              <CardTitle className="text-xl">Tạo dự án mới</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="flex gap-2">
                <Input
                  placeholder="Nhập tên dự án..."
                  value={newProjectName}
                  onChange={(e) => setNewProjectName(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter') {
                      createProject();
                    }
                  }}
                  className="flex-1"
                />
                <Button 
                  onClick={createProject} 
                  className="bg-[#f97316] hover:bg-[#ea580c] text-white"
                >
                  <Plus className="mr-2 h-4 w-4" /> Tạo dự án
                </Button>
              </div>
            </CardContent>
          </Card>

          {/* Projects Grid */}
          {projects.length > 0 ? (
            <div className="flex flex-col gap-4">
              <div className="flex items-center justify-between">
                <h3 className="text-lg font-bold text-slate-900 dark:text-white">Recent Projects</h3>
                <Link href="/projects" className="text-slate-500 dark:text-slate-400 hover:text-[#f97316] text-sm font-medium flex items-center gap-1">
                  View all
                  <span className="material-symbols-outlined text-[18px]">arrow_forward</span>
                </Link>
              </div>
              <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
                {projects.map((project: any) => (
                  <Link href={`/projects/${project.id}`} key={project.id}>
                    <Card className="bg-white dark:bg-slate-800 hover:shadow-lg transition-all duration-200 cursor-pointer border border-slate-200 dark:border-slate-700 hover:border-[#f97316] h-full">
                      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                        <CardTitle className="text-lg font-semibold truncate flex-1 text-slate-900 dark:text-white">
                          {project.name}
                        </CardTitle>
                        <Folder className="h-5 w-5 text-[#f97316] flex-shrink-0 ml-2" />
                      </CardHeader>
                      <CardContent>
                        <div className="text-sm text-slate-500 dark:text-slate-400">
                          {project.files?.length || 0} files
                        </div>
                      </CardContent>
                    </Card>
                  </Link>
                ))}
              </div>
            </div>
          ) : (
            <Card className="text-center py-12 bg-white dark:bg-slate-800">
              <CardContent>
                <Folder className="h-16 w-16 mx-auto mb-4 text-slate-400 dark:text-slate-500 opacity-50" />
                <h3 className="text-lg font-semibold mb-2 text-slate-900 dark:text-white">Chưa có dự án nào</h3>
                <p className="text-slate-500 dark:text-slate-400 mb-4">Tạo dự án đầu tiên của bạn để bắt đầu</p>
              </CardContent>
            </Card>
          )}
        </div>
      </main>
    </div>
  )
}
