//! Bounded, immutable snapshots for PDF edits. History belongs to one open tab.
use super::documents::Document;
use serde::{Deserialize, Serialize};
use std::{collections::VecDeque, sync::Arc};

#[derive(Deserialize, Serialize)]
#[serde(tag = "kind", rename_all = "lowercase", deny_unknown_fields)]
pub enum Edit {
    Rotate {
        page: usize,
        degrees: i16,
    },
    Crop {
        page: usize,
        rect: [f64; 4],
    },
    Highlight {
        page: usize,
        rect: [f64; 4],
        text: String,
    },
    Note {
        page: usize,
        rect: [f64; 4],
        text: String,
    },
    #[serde(rename = "text-object")]
    TextObject {
        page: usize,
        object_id: String,
        text: String,
    },
    #[serde(rename = "reflow-object")]
    ReflowObject {
        page: usize,
        object_id: String,
        text: String,
        rect: [f64; 4],
    },
    #[serde(rename = "rectangle-object")]
    RectangleObject {
        page: usize,
        object_id: String,
        rect: [f64; 4],
    },
    Layer {
        layer_id: String,
        visible: bool,
    },
    #[serde(rename = "image-object")]
    ImageObject {
        page: usize,
        object_id: String,
        rect: [f64; 4],
    },
    Arrange {
        pages: Vec<usize>,
    },
    Ocr {
        language: String,
    },
    Form {
        values: std::collections::BTreeMap<String, String>,
        flatten: bool,
    },
    Review {
        operation: String,
        text: String,
        pages: String,
    },
    Merge,
}

impl Edit {
    pub fn output_pages(&self, current: usize, additional: Option<usize>) -> Result<usize, String> {
        if matches!(self, Edit::Merge) != additional.is_some() {
            return Err("Select a second PDF only for merge.".into());
        }
        match self {
            Edit::Form { values, flatten }
                if (*flatten || !values.is_empty())
                    && values.len() <= 256
                    && values
                        .iter()
                        .all(|(k, v)| k.len() <= 1024 && v.len() <= 512) =>
            {
                Ok(current)
            }
            Edit::Review {
                operation,
                text,
                pages,
            } if matches!(operation.as_str(), "stamp" | "watermark" | "compress")
                && text.len() <= 64
                && pages.len() <= 400 =>
            {
                Ok(current)
            }
            Edit::Ocr { language } if matches!(language.as_str(), "eng" | "fra" | "deu") => {
                Ok(current)
            }
            Edit::Merge => current
                .checked_add(additional.unwrap())
                .filter(|n| *n <= 100)
                .ok_or_else(|| "Combined PDF exceeds 100 pages.".into()),
            Edit::Arrange { pages } => {
                if pages.is_empty() || pages.len() > current {
                    return Err("Choose one or more distinct pages.".into());
                }
                let mut seen = [false; 100];
                for &p in pages {
                    if p >= current || std::mem::replace(&mut seen[p], true) {
                        return Err("Choose distinct existing pages.".into());
                    }
                }
                Ok(pages.len())
            }
            Edit::Rotate { page, degrees }
                if *page < current && matches!(degrees, -90 | 90 | 180 | 270) =>
            {
                Ok(current)
            }
            Edit::TextObject {
                page,
                object_id,
                text,
            } if *page < current
                && object_id.len() <= 100
                && (1..=512).contains(&text.len())
                && text.bytes().all(|b| (32..=126).contains(&b)) =>
            {
                Ok(current)
            }
            Edit::Layer { layer_id, .. } if layer_id.len() <= 100 => Ok(current),
            Edit::ReflowObject {
                object_id, text, ..
            } if object_id.len() > 100 || text.is_empty() || text.len() > 2048 => {
                Err("Invalid reflow request.".into())
            }
            Edit::ImageObject { object_id, .. } | Edit::RectangleObject { object_id, .. }
                if object_id.len() > 100 =>
            {
                Err("Invalid object reference.".into())
            }
            Edit::ReflowObject { page, rect, .. }
            | Edit::RectangleObject { page, rect, .. }
            | Edit::ImageObject { page, rect, .. }
            | Edit::Crop { page, rect }
            | Edit::Highlight { page, rect, .. }
            | Edit::Note { page, rect, .. }
                if *page < current
                    && rect.iter().all(|v| (0.0..=1.0).contains(v))
                    && rect[0] < rect[2]
                    && rect[1] < rect[3] =>
            {
                match self {
                    Edit::Note { text, .. } if text.trim().is_empty() => {
                        Err("Enter a note.".into())
                    }
                    Edit::Note { text, .. } | Edit::Highlight { text, .. }
                        if text.chars().count() > 4096 =>
                    {
                        Err("Annotation is too long.".into())
                    }
                    _ => Ok(current),
                }
            }
            _ => Err("Choose a valid page, rotation or region.".into()),
        }
    }
}

#[derive(Serialize)]
#[serde(rename_all = "camelCase")]
pub struct PdfState {
    pub pages: usize,
    pub revision: u64,
    pub pdf_dirty: bool,
    pub can_undo_pdf: bool,
    pub can_redo_pdf: bool,
}

#[derive(Default)]
pub struct History {
    past: VecDeque<Arc<Document>>,
    future: VecDeque<Arc<Document>>,
    saved: u64,
}

impl History {
    pub fn push(&mut self, previous: &Document) {
        self.future.clear();
        self.past.push_back(previous.archived());
        self.trim();
    }
    fn trim(&mut self) {
        let mut size: u64 = self
            .past
            .iter()
            .chain(self.future.iter())
            .map(|d| d.bytes)
            .sum();
        while self.past.len() + self.future.len() > 12 || size > 128 * 1024 * 1024 {
            let distant = if self.past.len() >= self.future.len() {
                &mut self.past
            } else {
                &mut self.future
            };
            size -= distant.pop_front().expect("history over limit").bytes;
        }
    }
    pub fn travel(&mut self, current: &Document, redo: bool) -> Result<Arc<Document>, String> {
        let next = if redo {
            let next = self.future.pop_back().ok_or("Nothing to redo.")?;
            self.past.push_back(current.archived());
            next
        } else {
            let prev = self.past.pop_back().ok_or("Nothing to undo.")?;
            self.future.push_back(current.archived());
            prev
        };
        self.trim();
        Ok(next)
    }
    pub fn saved(&mut self, revision: u64) {
        self.saved = revision;
    }
    pub fn state(&self, current: &Document) -> PdfState {
        PdfState {
            pages: current.pages,
            revision: current.revision,
            pdf_dirty: current.revision != self.saved,
            can_undo_pdf: !self.past.is_empty(),
            can_redo_pdf: !self.future.is_empty(),
        }
    }
}
