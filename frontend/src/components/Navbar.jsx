import { Menu, Bell, User, Bike } from 'lucide-react'

export default function Navbar() {
  return (
    <nav className="bg-white shadow-sm border-b border-gray-100 sticky top-0 z-50">
      <div className="max-w-6xl mx-auto px-4 h-14 flex items-center justify-between">

        {/* Left — hamburger */}
        <button className="p-2 rounded hover:bg-gray-100 transition-colors">
          <Menu size={20} className="text-gray-600" />
        </button>

        {/* Centre — brand */}
        <div className="flex items-center gap-2 select-none">
          <span className="font-bold text-brand-green text-lg tracking-tight">
            FormFlow
          </span>
          <span className="hidden sm:block text-gray-300 text-base">|</span>
          <span className="hidden sm:block text-gray-500 text-sm font-medium">
            Claim Form OCR
          </span>
        </div>

        {/* Right icons */}
        <div className="flex items-center gap-0.5">
          <button className="p-2 rounded hover:bg-gray-100 transition-colors">
            <Bike size={20} className="text-gray-600" />
          </button>

          <button className="relative p-2 rounded hover:bg-gray-100 transition-colors">
            <Bell size={20} className="text-gray-600" />
            <span className="absolute top-1.5 right-1.5 w-4 h-4 bg-brand-green text-white
                             text-[9px] font-bold rounded-full flex items-center justify-center
                             leading-none">
              1
            </span>
          </button>

          <button className="ml-1 w-8 h-8 rounded-full bg-gray-200 flex items-center
                             justify-center hover:bg-gray-300 transition-colors">
            <User size={15} className="text-gray-600" />
          </button>
        </div>
      </div>
    </nav>
  )
}
