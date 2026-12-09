; Offer Azeo in Open With and Default Apps for formats the desktop importer reads.
!define AZEO_CAPABILITIES "Software\Azeo Document Studio\Capabilities"

!macro AzeoRegisterType EXT LABEL
  WriteRegStr SHCTX "Software\Classes\AzeoStudio.${EXT}" "" "${LABEL}"
  WriteRegStr SHCTX "Software\Classes\AzeoStudio.${EXT}\DefaultIcon" "" '"$INSTDIR\document-icons\${EXT}.ico",0'
  WriteRegStr SHCTX "Software\Classes\AzeoStudio.${EXT}\shell\open\command" "" '"$INSTDIR\${MAINBINARYNAME}.exe" "%1"'
!macroend

!macro AzeoOfferExtension EXT TYPE
  WriteRegStr SHCTX "Software\Classes\.${EXT}\OpenWithProgids" "AzeoStudio.${TYPE}" ""
  WriteRegStr SHCTX "${AZEO_CAPABILITIES}\FileAssociations" ".${EXT}" "AzeoStudio.${TYPE}"
!macroend

!macro NSIS_HOOK_POSTINSTALL
  !insertmacro AzeoRegisterType "pdf" "PDF document"
  !insertmacro AzeoRegisterType "md" "Markdown document"
  !insertmacro AzeoRegisterType "docx" "Word document"
  !insertmacro AzeoRegisterType "xlsx" "Excel workbook"
  !insertmacro AzeoRegisterType "pptx" "PowerPoint presentation"
  !insertmacro AzeoOfferExtension "pdf" "pdf"
  !insertmacro AzeoOfferExtension "md" "md"
  !insertmacro AzeoOfferExtension "markdown" "md"
  !insertmacro AzeoOfferExtension "docx" "docx"
  !insertmacro AzeoOfferExtension "xlsx" "xlsx"
  !insertmacro AzeoOfferExtension "pptx" "pptx"
  WriteRegStr SHCTX "${AZEO_CAPABILITIES}" "ApplicationName" "Azeo Document Studio"
  WriteRegStr SHCTX "${AZEO_CAPABILITIES}" "ApplicationDescription" "PDF and Markdown workspace with Office import"
  WriteRegStr SHCTX "Software\RegisteredApplications" "Azeo Document Studio" "${AZEO_CAPABILITIES}"
  System::Call 'shell32::SHChangeNotify(i 0x08000000, i 0, p 0, p 0)'
!macroend

!macro AzeoRemoveType EXT
  DeleteRegValue SHCTX "Software\Classes\.${EXT}\OpenWithProgids" "AzeoStudio.${EXT}"
  DeleteRegKey SHCTX "Software\Classes\AzeoStudio.${EXT}"
!macroend

!macro NSIS_HOOK_POSTUNINSTALL
  !insertmacro AzeoRemoveType "pdf"
  !insertmacro AzeoRemoveType "md"
  !insertmacro AzeoRemoveType "docx"
  !insertmacro AzeoRemoveType "xlsx"
  !insertmacro AzeoRemoveType "pptx"
  DeleteRegValue SHCTX "Software\Classes\.markdown\OpenWithProgids" "AzeoStudio.md"
  DeleteRegValue SHCTX "Software\RegisteredApplications" "Azeo Document Studio"
  DeleteRegKey SHCTX "${AZEO_CAPABILITIES}"
  System::Call 'shell32::SHChangeNotify(i 0x08000000, i 0, p 0, p 0)'
!macroend
