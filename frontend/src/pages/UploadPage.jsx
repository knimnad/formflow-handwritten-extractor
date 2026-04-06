import { useState, useRef, useEffect, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Upload,
  FileImage,
  X,
  Loader2,
  ChevronDown,
  CheckCircle,
  AlertCircle,
  ClipboardPaste,
} from 'lucide-react'
import { fetchModels, fetchFormTypes, fetchGeminiModels, extractForm } from '../api/client'

export default function UploadPage() {
  const navigate = useNavigate()

  const [formTypes, setFormTypes] = useState([])
  const [models, setModels] = useState([])
  const [geminiModels, setGeminiModels] = useState([])
  const [selectedFormType, setSelectedFormType] = useState('')
  const [selectedModel, setSelectedModel] = useState('')
  const [selectedGeminiModel, setSelectedGeminiModel] = useState('')

  const [file, setFile] = useState(null)
  const [preview, setPreview] = useState(null)
  const [dragging, setDragging] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const fileInputRef = useRef(null)

  /* ── Load form types + models on mount ──────────────────────────────────── */
  useEffect(() => {
    Promise.all([fetchFormTypes(), fetchModels(), fetchGeminiModels()])
      .then(([types, mods, gm]) => {
        setFormTypes(types)
        setModels(mods)
        setGeminiModels(gm)
        if (types.length) setSelectedFormType(types[0].id)
        const configured = mods.find((m) => m.configured)
        setSelectedModel(configured ? configured.id : mods[0]?.id ?? '')
        setSelectedGeminiModel(gm[0]?.id ?? '')
      })
      .catch(() => setError('Could not reach the backend. Make sure the server is running.'))
  }, [])

  /* ── Clipboard paste support ────────────────────────────────────────────── */
  useEffect(() => {
    const handlePaste = (e) => {
      const items = e.clipboardData?.items
      if (!items) return
      for (const item of items) {
        if (item.type.startsWith('image/')) {
          acceptFile(item.getAsFile())
          break
        }
      }
    }
    window.addEventListener('paste', handlePaste)
    return () => window.removeEventListener('paste', handlePaste)
  }, []) // eslint-disable-line react-hooks/exhaustive-deps

  /* ── File acceptance ─────────────────────────────────────────────────────── */
  const acceptFile = useCallback((f) => {
    if (!f) return
    setFile(f)
    setError('')
    const reader = new FileReader()
    reader.onloadend = () => setPreview(reader.result)
    reader.readAsDataURL(f)
  }, [])

  /* ── Drag & drop handlers ───────────────────────────────────────────────── */
  const handleDrop = useCallback(
    (e) => {
      e.preventDefault()
      setDragging(false)
      const dropped = e.dataTransfer.files[0]
      if (dropped) acceptFile(dropped)
    },
    [acceptFile]
  )

  const handleDragOver = (e) => {
    e.preventDefault()
    setDragging(true)
  }
  const handleDragLeave = () => setDragging(false)

  const handleFileChange = (e) => {
    const f = e.target.files[0]
    if (f) acceptFile(f)
  }

  const clearFile = () => {
    setFile(null)
    setPreview(null)
    if (fileInputRef.current) fileInputRef.current.value = ''
  }

  /* ── Extract ────────────────────────────────────────────────────────────── */
  const handleExtract = async () => {
    if (!file) { setError('Please select an image first.'); return }
    if (!selectedFormType) { setError('Please select a form type.'); return }
    if (!selectedModel) { setError('Please select an AI model.'); return }
    if (!selectedGeminiModel) { setError('Please select a Gemini model.'); return }

    setLoading(true)
    setError('')
    try {
      const result = await extractForm({
        file,
        model: selectedModel,
        formType: selectedFormType,
        geminiModel: selectedGeminiModel,
      })
      const modelLabel = models.find((m) => m.id === selectedModel)?.name ?? selectedModel
      const formLabel = formTypes.find((f) => f.id === selectedFormType)?.name ?? selectedFormType
      const geminiModelLabel = geminiModels.find((m) => m.id === selectedGeminiModel)?.name ?? selectedGeminiModel
      navigate('/preview', {
        state: {
          fields: result.fields,
          formType: selectedFormType,
          formLabel,
          model: selectedModel,
          modelLabel,
          geminiModel: selectedGeminiModel,
          geminiModelLabel,
          filename: file.name,
        },
      })
    } catch (err) {
      setError(
        err.response?.data?.detail ??
          err.message ??
          'Extraction failed. Please check the server and try again.'
      )
    } finally {
      setLoading(false)
    }
  }

  const canExtract = !!file && !!selectedFormType && !!selectedModel && !!selectedGeminiModel && !loading

  /* ── Render ─────────────────────────────────────────────────────────────── */
  return (
    <div className="max-w-3xl mx-auto">
      {/* Page title */}
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-900">Extract Handwritten Form Data</h1>
        <p className="text-sm text-gray-500 mt-1">
          Upload a photo or scan of a filled insurance form. The AI will read the handwritten
          answers and map them to each question automatically.
        </p>
      </div>

      {/* ── Step 1 — Form type & model ───────────────────────────────────── */}
      <div className="card">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">

          {/* Form type */}
          <div>
            <label className="field-label">
              Form Type
            </label>
            <div className="relative">
              <select
                className="field-input appearance-none pr-8 cursor-pointer"
                value={selectedFormType}
                onChange={(e) => setSelectedFormType(e.target.value)}
              >
                {formTypes.map((ft) => (
                  <option key={ft.id} value={ft.id}>
                    {ft.name}
                  </option>
                ))}
              </select>
              <ChevronDown
                size={15}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 pointer-events-none"
              />
            </div>
          </div>

          {/* AI Model */}
          <div>
            <label className="field-label">AI Model</label>
            <div className="space-y-2">
              {models.map((m) => (
                <label
                  key={m.id}
                  className={`flex items-center gap-3 p-2.5 rounded border cursor-pointer
                    transition-colors ${
                      selectedModel === m.id
                        ? 'border-amana-blue bg-blue-50'
                        : 'border-gray-200 hover:border-gray-300 bg-white'
                    }`}
                >
                  <input
                    type="radio"
                    name="model"
                    value={m.id}
                    checked={selectedModel === m.id}
                    onChange={() => setSelectedModel(m.id)}
                    className="accent-amana-blue shrink-0"
                  />
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className="text-sm font-medium text-gray-800">{m.name}</span>
                      {m.configured ? (
                        <span className="text-[10px] bg-green-100 text-green-700 px-1.5 py-0.5 rounded font-semibold">
                          Ready
                        </span>
                      ) : (
                        <span className="text-[10px] bg-amber-100 text-amber-700 px-1.5 py-0.5 rounded font-semibold">
                          Not configured
                        </span>
                      )}
                    </div>
                    <p className="text-xs text-gray-500 truncate">{m.description}</p>
                  </div>
                </label>
              ))}
            </div>
          </div>
        </div>

        {/* Gemini model */}
        <div className="mt-5">
          <label className="field-label">Gemini Model</label>
          <div className="relative max-w-md">
            <select
              className="field-input appearance-none pr-8 cursor-pointer"
              value={selectedGeminiModel}
              onChange={(e) => setSelectedGeminiModel(e.target.value)}
            >
              {geminiModels.map((gm) => (
                <option key={gm.id} value={gm.id}>
                  {gm.name}
                </option>
              ))}
            </select>
            <ChevronDown
              size={15}
              className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 pointer-events-none"
            />
          </div>
          <p className="text-xs text-gray-500 mt-1">
            Applied to Gemini extraction and Gemini-based mapping steps.
          </p>
        </div>
      </div>

      {/* ── Step 2 — Image upload ────────────────────────────────────────── */}
      <div className="card">
        {!preview ? (
          /* Drop zone */
          <div
            onDrop={handleDrop}
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            onClick={() => fileInputRef.current?.click()}
            className={`border-2 border-dashed rounded-lg py-14 px-6 flex flex-col items-center
              justify-center cursor-pointer transition-colors select-none ${
                dragging
                  ? 'border-amana-blue bg-blue-50'
                  : 'border-gray-300 hover:border-amana-blue hover:bg-blue-50/30'
              }`}
          >
            <Upload
              size={40}
              className={`mb-3 transition-colors ${
                dragging ? 'text-amana-blue' : 'text-gray-400'
              }`}
            />
            <p className="text-sm font-medium text-gray-600 text-center">
              Drag & drop, Browse, or click here and{' '}
              <kbd className="px-1.5 py-0.5 bg-gray-100 border border-gray-300 rounded text-xs font-mono">
                Ctrl+V
              </kbd>{' '}
              to paste
            </p>
            <p className="text-xs text-gray-400 mt-1.5 flex items-center gap-1">
              <ClipboardPaste size={12} />
              Supports PNG, JPG, BMP, TIFF, WebP — up to 20 MB
            </p>
            <button
              type="button"
              onClick={(e) => {
                e.stopPropagation()
                fileInputRef.current?.click()
              }}
              className="mt-5 px-5 py-2 bg-white border border-gray-300 rounded text-sm
                         font-medium text-gray-700 hover:bg-gray-50 transition-colors shadow-sm"
            >
              Browse Files
            </button>
            <input
              ref={fileInputRef}
              type="file"
              accept="image/png,image/jpeg,image/jpg,image/bmp,image/tiff,image/webp"
              className="hidden"
              onChange={handleFileChange}
            />
          </div>
        ) : (
          /* Image preview */
          <div>
            <div className="relative">
              <button
                onClick={clearFile}
                title="Remove image"
                className="absolute top-2 right-2 z-10 bg-white border border-gray-200 rounded-full
                           p-1.5 shadow hover:bg-red-50 hover:border-red-300 transition-colors"
              >
                <X size={14} className="text-gray-500" />
              </button>
              <img
                src={preview}
                alt="Selected form"
                className="w-full max-h-[500px] object-contain rounded-lg border border-gray-200"
              />
            </div>
            <div className="flex items-center gap-2 mt-3 px-1">
              <FileImage size={15} className="text-amana-green shrink-0" />
              <span className="text-sm text-gray-700 truncate font-medium">{file?.name}</span>
              <span className="text-xs text-gray-400 ml-auto shrink-0">
                {file ? (file.size / 1024).toFixed(1) + ' KB' : ''}
              </span>
            </div>
          </div>
        )}
      </div>

      {/* Error banner */}
      {error && (
        <div className="flex items-start gap-2 bg-red-50 border border-red-200 text-red-700
                        text-sm rounded-lg px-4 py-3 mb-4">
          <AlertCircle size={16} className="shrink-0 mt-0.5" />
          {error}
        </div>
      )}

      {/* ── Extract button ───────────────────────────────────────────────── */}
      <div className="flex items-center justify-between pb-4">
        <p className="text-xs text-gray-400">
          {file ? (
            <span className="flex items-center gap-1 text-amana-green">
              <CheckCircle size={13} /> Image ready
            </span>
          ) : (
            'No image selected'
          )}
        </p>
        <button
          onClick={handleExtract}
          disabled={!canExtract}
          className={`flex items-center gap-2 px-8 py-2.5 rounded font-semibold text-sm
            transition-colors ${
              canExtract
                ? 'bg-amana-green hover:bg-amana-green-dark text-white shadow-sm'
                : 'bg-gray-200 text-gray-400 cursor-not-allowed'
            }`}
        >
          {loading ? (
            <>
              <Loader2 size={16} className="animate-spin" />
              Extracting…
            </>
          ) : (
            <>
              <Upload size={16} />
              Extract Handwritten Data
            </>
          )}
        </button>
      </div>
    </div>
  )
}
