;;; MapBook_dcl.lsp
;;; Reads mapbook_config.json + current drawing XDATA; writes JSON only when settings change.

(defun _ocs-mapbook-dir (/ )
  (if (and (boundp '*ocs-py-dir*) *ocs-py-dir* (/= *ocs-py-dir* ""))
    *ocs-py-dir*
    (strcat (getenv "APPDATA") "/OpenCADStudio/plugins/my.ocs.tools/OCS-py")
  )
)

(defun _mapbook-json-unescape (s / pos out)
  (setq out "")
  (while (setq pos (vl-string-search "\\\\" s))
    (setq out (strcat out (substr s 1 pos) "\\")
          s   (substr s (+ pos 3)))
  )
  (strcat out s)
)

(defun _mapbook-json-escape (s / i ch out)
  (setq i 1 out "")
  (while (<= i (strlen s))
    (setq ch (substr s i 1))
    (cond
      ((= ch "\\") (setq out (strcat out "\\\\")))
      ((= ch "\"") (setq out (strcat out "\\\"")))
      (t           (setq out (strcat out ch)))
    )
    (setq i (1+ i))
  )
  out
)

(defun _mapbook-read-json (jsonPath / f line colonPos k v out)
  (setq out '())
  (if (setq f (open jsonPath "r"))
    (progn
      (while (setq line (read-line f))
        (setq line (vl-string-trim " \t\r\n," line))
        (if (and (/= line "") (/= line "{") (/= line "}")
                 (setq colonPos (vl-string-search ":" line)))
          (progn
            (setq k (vl-string-trim " \t\"" (substr line 1 colonPos))
                  v (vl-string-trim " \t" (substr line (+ colonPos 2))))
            (if (and (>= (strlen v) 2)
                     (= (substr v 1 1) "\"")
                     (= (substr v (strlen v) 1) "\""))
              (setq v (_mapbook-json-unescape (substr v 2 (- (strlen v) 2))))
              (cond
                ((= (strcase v) "TRUE")  (setq v "1"))
                ((= (strcase v) "FALSE") (setq v "0"))
              )
            )
            (setq out (cons (cons k v) out))
          )
        )
      )
      (close f)
    )
  )
  out
)

(defun _mapbook-read-xdata (/ ss ent xd appData out pair eqPos k v)
  (setq out '())
  (if (setq ss (ssget "_X" '((0 . "POINT") (8 . "OCS-PY-CFG-MAPBOOK"))))
    (progn
      (setq ent (ssname ss 0))
      (setq xd (assoc -3 (entget ent '("OCS_PY_CFG"))))
      (if xd
        (progn
          (setq appData (cdr (assoc "OCS_PY_CFG" (cdr xd))))
          (foreach item appData
            (if (= (car item) 1000)
              (progn
                (setq pair (cdr item))
                (setq eqPos (vl-string-search "=" pair))
                (if eqPos
                  (progn
                    (setq k (substr pair 1 eqPos)
                          v (substr pair (+ eqPos 2)))
                    (setq out (cons (cons k v) out))
                  )
                )
              )
            )
          )
        )
      )
    )
  )
  out
)

(defun _mapbook-write-json (jsonPath minX minY maxX maxY scl ovl vpW vpH vpCx vpCy tpl blk clr / f)
  (if (setq f (open jsonPath "w"))
    (progn
      (write-line "{" f)
      (write-line (strcat "  \"min_x\": " minX ",") f)
      (write-line (strcat "  \"min_y\": " minY ",") f)
      (write-line (strcat "  \"max_x\": " maxX ",") f)
      (write-line (strcat "  \"max_y\": " maxY ",") f)
      (write-line (strcat "  \"scale\": " scl ",") f)
      (write-line (strcat "  \"overlap\": " ovl ",") f)
      (write-line (strcat "  \"vp_w\": " vpW ",") f)
      (write-line (strcat "  \"vp_h\": " vpH ",") f)
      (write-line (strcat "  \"vp_cx\": " vpCx ",") f)
      (write-line (strcat "  \"vp_cy\": " vpCy ",") f)
      (write-line (strcat "  \"tpl_file\": \"" (_mapbook-json-escape tpl) "\",") f)
      (write-line (strcat "  \"blk_name\": \"" (_mapbook-json-escape blk) "\",") f)
      (write-line "  \"att_tag\": \"MB-ID\"," f)
      (write-line (strcat "  \"clear\": " (if (= clr "1") "true" "false")) f)
      (write-line "}" f)
      (close f)
    )
  )
)

(defun _set-mapbook-cfg-xdata (minX minY maxX maxY scl ovl vpW vpH vpCx vpCy tpl blk clr / ss ent edata xdata)
  (regapp "OCS_PY_CFG")
  (setq ss (ssget "_X" '((0 . "POINT") (8 . "OCS-PY-CFG-MAPBOOK"))))
  (if ss
    (setq ent (ssname ss 0))
    (progn
      (entmake '((0 . "POINT") (8 . "OCS-PY-CFG-MAPBOOK") (10 0.0 0.0 0.0)))
      (setq ent (entlast))
    )
  )
  (setq edata (entget ent))
  (setq xdata
    (list
      (list -3
        (list "OCS_PY_CFG"
          (cons 1000 "tool=MAPBOOK")
          (cons 1000 (strcat "min_x=" minX))
          (cons 1000 (strcat "min_y=" minY))
          (cons 1000 (strcat "max_x=" maxX))
          (cons 1000 (strcat "max_y=" maxY))
          (cons 1000 (strcat "scale=" scl))
          (cons 1000 (strcat "overlap=" ovl))
          (cons 1000 (strcat "vp_w=" vpW))
          (cons 1000 (strcat "vp_h=" vpH))
          (cons 1000 (strcat "vp_cx=" vpCx))
          (cons 1000 (strcat "vp_cy=" vpCy))
          (cons 1000 (strcat "tpl_file=" tpl))
          (cons 1000 (strcat "blk_name=" blk))
          (cons 1000 "att_tag=MB-ID")
          (cons 1000 (strcat "clear=" clr))
        )
      )
    )
  )
  (entmod (append edata xdata))
)

(defun _mapbook-cfg-val (alist key default / found)
  (setq found (assoc key alist))
  (if (and found (/= (cdr found) "")) (cdr found) default)
)

(defun _mapbook-ensure-block (blkName tplPath / oldEcho ent)
  (if (and (/= blkName "") (not (tblsearch "BLOCK" blkName)))
    (if (findfile tplPath)
      (progn
        (setq oldEcho (getvar "CMDECHO"))
        (setvar "CMDECHO" 0)
        (command "_.-INSERT" tplPath "0,0,0" "1" "1" "0")
        (if (setq ent (entlast))
          (entdel ent)
        )
        (setvar "CMDECHO" oldEcho)
        (princ (strcat "\nLoaded title block '" blkName "' from " tplPath))
      )
      (princ (strcat "\nWarning: Template file not found: " tplPath))
    )
  )
)

(defun c:MAPBOOKDLG ( / baseDir dcl_path json_path dcl_id status saved xdSaved
                        origMinX origMinY origMaxX origMaxY origScl origOvl
                        origVpW origVpH origVpCx origVpCy origTpl origClr
                        minX minY maxX maxY scl ovl vpW vpH vpCx vpCy tpl blk clr
                        fpicked changed )
  (setq baseDir   (_ocs-mapbook-dir)
        dcl_path  (strcat baseDir "/MapBook.dcl")
        json_path (strcat baseDir "/mapbook_config.json")
        saved     (_mapbook-read-json json_path)
        xdSaved   (_mapbook-read-xdata)
  )

  (setq origMinX (_mapbook-cfg-val saved "min_x" "0")
        origMinY (_mapbook-cfg-val saved "min_y" "0")
        origMaxX (_mapbook-cfg-val saved "max_x" "0")
        origMaxY (_mapbook-cfg-val saved "max_y" "0")
        origScl  (_mapbook-cfg-val saved "scale" "2500")
        origOvl  (_mapbook-cfg-val saved "overlap" "10")
        origVpW  (_mapbook-cfg-val saved "vp_w" "380")
        origVpH  (_mapbook-cfg-val saved "vp_h" "250")
        origVpCx (_mapbook-cfg-val saved "vp_cx" "210")
        origVpCy (_mapbook-cfg-val saved "vp_cy" "158")
        origTpl  (_mapbook-cfg-val saved "tpl_file" "F:\\GIS-DATA\\A3L-MAPBOOK.dwg")
        origClr  (_mapbook-cfg-val saved "clear" "1")
  )

  ;; Prefer current drawing's picked extents if Pick MapBook Area was used
  (setq minX (_mapbook-cfg-val xdSaved "min_x" origMinX)
        minY (_mapbook-cfg-val xdSaved "min_y" origMinY)
        maxX (_mapbook-cfg-val xdSaved "max_x" origMaxX)
        maxY (_mapbook-cfg-val xdSaved "max_y" origMaxY)
        scl  origScl  ovl  origOvl  vpW  origVpW  vpH  origVpH
        vpCx origVpCx vpCy origVpCy tpl  origTpl  clr  origClr)

  (setq status 3)
  (while (= status 3)
    (setq dcl_id (load_dialog dcl_path))
    (if (or (< dcl_id 0) (not (new_dialog "mapbook_dialog" dcl_id)))
      (progn
        (princ (strcat "\nError: Could not load " dcl_path))
        (exit)
      )
    )

    (set_tile "min_x" minX)
    (set_tile "min_y" minY)
    (set_tile "max_x" maxX)
    (set_tile "max_y" maxY)
    (set_tile "scale" scl)
    (set_tile "overlap" ovl)
    (set_tile "vp_w" vpW)
    (set_tile "vp_h" vpH)
    (set_tile "vp_cx" vpCx)
    (set_tile "vp_cy" vpCy)
    (set_tile "tpl_file" tpl)
    (set_tile "clear_old" clr)

    (action_tile "browse_tpl"
      "(setq minX (get_tile \"min_x\") minY (get_tile \"min_y\")
             maxX (get_tile \"max_x\") maxY (get_tile \"max_y\")
             scl (get_tile \"scale\") ovl (get_tile \"overlap\")
             vpW (get_tile \"vp_w\") vpH (get_tile \"vp_h\")
             vpCx (get_tile \"vp_cx\") vpCy (get_tile \"vp_cy\")
             tpl (get_tile \"tpl_file\") clr (get_tile \"clear_old\"))
       (done_dialog 3)"
    )
    (action_tile "accept"
      "(setq minX (get_tile \"min_x\") minY (get_tile \"min_y\")
             maxX (get_tile \"max_x\") maxY (get_tile \"max_y\")
             scl (get_tile \"scale\") ovl (get_tile \"overlap\")
             vpW (get_tile \"vp_w\") vpH (get_tile \"vp_h\")
             vpCx (get_tile \"vp_cx\") vpCy (get_tile \"vp_cy\")
             tpl (get_tile \"tpl_file\") clr (get_tile \"clear_old\"))
       (done_dialog 1)"
    )
    (action_tile "cancel" "(done_dialog 0)")

    (setq status (start_dialog))
    (unload_dialog dcl_id)

    (if (= status 3)
      (if (setq fpicked (getfiled "Select MapBook Template DWG" tpl "dwg;dwt" 4))
        (setq tpl fpicked)
      )
    )
  )

  (if (= status 1)
    (progn
      (setq blk (vl-filename-base tpl))
      (_mapbook-ensure-block blk tpl)
      (_set-mapbook-cfg-xdata minX minY maxX maxY scl ovl vpW vpH vpCx vpCy tpl blk clr)

      (setq changed
        (or (/= minX origMinX) (/= minY origMinY)
            (/= maxX origMaxX) (/= maxY origMaxY)
            (/= scl  origScl)  (/= ovl  origOvl)
            (/= vpW  origVpW)  (/= vpH  origVpH)
            (/= vpCx origVpCx) (/= vpCy origVpCy)
            (/= tpl  origTpl)  (/= clr  origClr))
      )
      (if changed
        (progn
          (_mapbook-write-json json_path minX minY maxX maxY scl ovl vpW vpH vpCx vpCy tpl blk clr)
          (princ (strcat "\nSaved changes to mapbook_config.json (Scale 1:" scl ", Overlap=" ovl "%)."))
        )
        (princ "\nMapBook settings unchanged (mapbook_config.json not rewritten).")
      )
    )

    (princ "\nMapBook settings cancelled.")
  )
  (princ)
)

