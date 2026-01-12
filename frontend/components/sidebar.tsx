"use client"

import Link from 'next/link'
import { usePathname } from 'next/navigation'
import Image from 'next/image'
import { FolderOpen, Users, Settings, Home } from 'lucide-react'
import { cn } from '@/lib/utils'
import { ThemeToggle } from './ui/theme-toggle'

export function Sidebar() {
  const pathname = usePathname()

  const navItems = [
    { href: '/', icon: Home, label: 'Projects', active: pathname === '/' },
    { href: '/projects', icon: FolderOpen, label: 'All Projects', active: pathname?.startsWith('/projects') && pathname !== '/' },
  ]

  return (
    <aside className="w-72 bg-[#0f1729] h-screen flex flex-col shrink-0 transition-all duration-300 border-r border-slate-800">
      {/* Logo Area */}
      <div className="h-16 flex items-center px-6 border-b border-white/10">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 relative flex items-center justify-center">
            <Image
              src="/logo.png"
              alt="IFM Insight Hub"
              width={32}
              height={32}
              style={{ width: 'auto', height: 'auto' }}
              className="object-contain"
              unoptimized
            />
          </div>
          <h1 className="text-white text-lg font-bold tracking-tight">IFM Insight Hub</h1>
        </div>
      </div>

      {/* Navigation Links */}
      <nav className="flex-1 px-4 py-6 space-y-2 overflow-y-auto custom-scrollbar">
        {navItems.map((item) => {
          const Icon = item.icon
          return (
            <Link
              key={item.href}
              href={item.href}
              className={cn(
                "flex items-center gap-3 px-3 py-2.5 rounded-lg transition-colors",
                item.active
                  ? "bg-white/10 text-white"
                  : "text-slate-400 hover:bg-white/5 hover:text-white"
              )}
            >
              <Icon className="h-5 w-5" />
              <span className="text-sm font-medium">{item.label}</span>
            </Link>
          )
        })}
      </nav>

      {/* Sidebar Footer */}
      <div className="p-6 border-t border-white/10 bg-black/20">
        <div className="flex items-center justify-between mb-4">
          <ThemeToggle />
        </div>
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-full bg-gradient-to-tr from-orange-500 to-orange-600 flex items-center justify-center text-white text-xs font-bold">
            U
          </div>
          <div className="flex-1 min-w-0">
            <p className="text-white text-sm font-medium truncate">User</p>
            <p className="text-slate-400 text-xs truncate">Researcher</p>
          </div>
        </div>
      </div>
    </aside>
  )
}

