use crate::web::{self, Files};
use anyhow::{Context, Result};
use std::path::Path;
use tiny_http::{Header, Method, Response, Server};
pub fn bind(port: u16) -> Result<Server> {
    let server = Server::http(("127.0.0.1", port)).map_err(|e| anyhow::anyhow!("{e}"))?;
    println!("http://{}/", server.server_addr());
    Ok(server)
}
pub fn serve(
    server: Server,
    mut load: impl FnMut() -> Result<Files>,
    index: &str,
    dev: bool,
) -> Result<()> {
    for req in server.incoming_requests() {
        let path = req.url().split('?').next().unwrap().trim_start_matches('/');
        if matches!(req.method(), Method::Get | Method::Head)
            && path.is_empty()
            && index.contains('/')
        {
            web::relative(index)?;
            let header = Header::from_bytes("Location", format!("/{index}"))
                .map_err(|_| anyhow::anyhow!("Invalid entry"))?;
            req.respond(Response::empty(302).with_header(header))?;
            continue;
        }
        let page = if path.is_empty() { index } else { path };
        let page = &if page.ends_with('/') {
            format!("{page}index.html")
        } else {
            page.to_owned()
        };
        let page = page.as_str();
        let (code, body, content) = if !matches!(req.method(), Method::Get | Method::Head) {
            (405, vec![], "text/plain")
        } else if web::relative(page).is_err() {
            (404, vec![], "text/plain")
        } else {
            match load() {
                Ok(mut files) => match files.remove(page) {
                    Some(data) if dev && page.ends_with(".html") => (
                        200,
                        web::strip_pwa(std::str::from_utf8(&data)?).into_bytes(),
                        web::mime(page),
                    ),
                    Some(data) => (200, data, web::mime(page)),
                    None if page == "favicon.ico" => (204, vec![], "image/x-icon"),
                    None => (404, vec![], "text/plain"),
                },
                Err(e) => {
                    eprintln!("{e:#}");
                    (
                        500,
                        format!("Build failed\n{e:#}").into_bytes(),
                        "text/plain; charset=utf-8",
                    )
                }
            }
        };
        let mut response = Response::from_data(body).with_status_code(code);
        for (key, value) in [
            ("Content-Type", content),
            ("Cache-Control", "no-store"),
            ("X-Content-Type-Options", "nosniff"),
        ] {
            response.add_header(Header::from_bytes(key, value).ok().context("header")?);
        }
        if let Err(e) = req.respond(response) {
            eprintln!("client disconnected: {e}");
        }
    }
    Ok(())
}
pub fn dev(root: &Path, port: u16, site: Option<String>, preview: bool) -> Result<()> {
    let mut c = web::load(root)?;
    if let Some(site) = site {
        c.site = site;
    }
    let mut cache = None;
    web::gather(root, &c, &mut cache)?;
    serve(
        bind(port)?,
        || web::gather(root, &c, &mut cache),
        &c.pages[0],
        !preview,
    )
}
