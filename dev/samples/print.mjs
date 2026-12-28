/* node print.mjs in.html out.pdf [contents]   A web page -> PDF, with the list of contents if wanted. */
import { pathToFileURL } from 'node:url';
import { open } from '../browser.mjs';
const [from, to, contents] = process.argv.slice(2), b = await open();
try { await (await b.page(pathToFileURL(from).href)).pdf(to, { contents: !!contents }); } finally { await b.close(); }
