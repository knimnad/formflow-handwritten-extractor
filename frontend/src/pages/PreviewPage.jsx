import { useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { ArrowLeft, ChevronRight, CheckCircle2, FileText, AlertCircle } from 'lucide-react'

export default function PreviewPage() {
  const { state } = useLocation()
  const navigate = useNavigate()

  /* Guard — redirect if navigated here without data */
  if (!state?.fields) {
    navigate('/', { replace: true })
    return null
  }

  const { fields: initialFields, formLabel, modelLabel, filename } = state

  const [fields, setFields] = useState(initialFields)
  const [submitted, setSubmitted] = useState(false)

  /* Group fields by section for card layout */
  const sections = fields.reduce((acc, field) => {
    const sec = field.section || 'General'
    if (!acc[sec]) acc[sec] = []
    acc[sec].push(field)
    return acc
  }, {})

  const updateField = (key, value) => {
    setFields((prev) => prev.map((f) => (f.key === key ? { ...f, value } : f)))
  }

  const filledCount = fields.filter(
    (f) => f.value !== null && f.value !== undefined && f.value !== ''
  ).length

  /* ── Proceed (DB step — placeholder) ─────────────────────────────────── */
  const handleProceed = () => setSubmitted(true)

  /* ── Success screen ─────────────────────────────────────────────────── */
  if (submitted) {
    return (
      <div className="max-w-3xl mx-auto">
        <div className="card flex flex-col items-center py-20 text-center">
          <CheckCircle2 size={72} className="text-amana-green mb-5" />
          <h2 className="text-2xl font-bold text-gray-900 mb-2">Data Ready</h2>
          <p className="text-gray-500 mb-1">
            <strong>{filledCount}</strong> fields extracted from{' '}
            <strong>{filename}</strong>.
          </p>
          <p className="text-sm text-gray-400 mb-8">
            Database integration will be connected in the next step.
          </p>
          <button onClick={() => navigate('/')} className="btn-primary">
            Process Another Form
          </button>
        </div>
      </div>
    )
  }

  /* ── Main preview ────────────────────────────────────────────────────── */
  return (
    <div className="max-w-5xl mx-auto">

      {/* Page header */}
      <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-4 mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">{formLabel}</h1>
          <p className="text-sm text-gray-500 mt-1 flex flex-wrap items-center gap-x-2 gap-y-1">
            <FileText size={13} className="shrink-0" />
            <span className="truncate max-w-[200px]">{filename}</span>
            <span className="text-gray-300">•</span>
            <span>
              Extracted with <strong>{modelLabel}</strong>
            </span>
            <span className="text-gray-300">•</span>
            <span className="text-amana-green font-semibold">
              {filledCount} / {fields.length} fields filled
            </span>
          </p>
        </div>
        <button
          onClick={() => navigate('/')}
          className="btn-secondary flex items-center gap-1.5 self-start"
        >
          <ArrowLeft size={15} />
          Back
        </button>
      </div>

      {/* Empty-field notice */}
      {filledCount < fields.length && (
        <div className="flex items-start gap-2 bg-amber-50 border border-amber-200 text-amber-700
                        text-sm rounded-lg px-4 py-3 mb-4">
          <AlertCircle size={16} className="shrink-0 mt-0.5" />
          <span>
            {fields.length - filledCount} field(s) could not be read — they are shown empty.
            You can fill them in manually before proceeding.
          </span>
        </div>
      )}

      {/* ── Sections ────────────────────────────────────────────────────── */}
      {Object.entries(sections).map(([sectionName, sectionFields]) => (
        <div key={sectionName} className="card">
          <h2 className="section-header">{sectionName}</h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-x-6 gap-y-5">
            {sectionFields.map((field) => (
              <FieldInput
                key={field.key}
                field={field}
                onChange={(val) => updateField(field.key, val)}
              />
            ))}
          </div>
        </div>
      ))}

      {/* Bottom actions */}
      <div className="flex items-center justify-between pb-8">
        <button
          onClick={() => navigate('/')}
          className="btn-secondary flex items-center gap-1.5"
        >
          <ArrowLeft size={15} />
          Back
        </button>
        <button
          onClick={handleProceed}
          className="btn-primary flex items-center gap-2"
        >
          Proceed
          <ChevronRight size={16} />
        </button>
      </div>
    </div>
  )
}

/* ── Individual field renderer ─────────────────────────────────────────────── */
function FieldInput({ field, onChange }) {
  const { label, type, value } = field
  const display = value ?? ''
  const isFilled = display !== ''

  /* Textarea — spans all 3 columns */
  if (type === 'textarea') {
    return (
      <div className="md:col-span-3">
        <label className="field-label">{label}</label>
        <textarea
          className="field-textarea"
          rows={4}
          value={display}
          placeholder={`Enter ${label.toLowerCase()}`}
          onChange={(e) => onChange(e.target.value)}
        />
      </div>
    )
  }

  /* Checkbox — display the ticked option as text */
  if (type === 'checkbox') {
    return (
      <div>
        <label className="field-label">{label}</label>
        <input
          type="text"
          className={isFilled ? 'field-input-filled' : 'field-input-empty'}
          value={display}
          placeholder="—"
          onChange={(e) => onChange(e.target.value)}
        />
      </div>
    )
  }

  /* Standard text / date field */
  return (
    <div>
      <label className="field-label">{label}</label>
      <input
        type="text"
        className={isFilled ? 'field-input-filled' : 'field-input-empty'}
        value={display}
        placeholder={label}
        onChange={(e) => onChange(e.target.value)}
      />
    </div>
  )
}
