/* Offline analysis harness, not a kernel or genksyms build modification.
 * It reuses the pinned source's original read_reference/export_symbol engine.
 * Captured .symtypes already contains parsed declarations, so no C parser is
 * involved. Imported reference nodes are marked declared before expansion.
 */
#ifndef GENKSYMS_SOURCE
#error "Compile with -DGENKSYMS_SOURCE=\"/absolute/path/to/genksyms.c\""
#endif
#define main genksyms_unused_original_main
#include GENKSYMS_SOURCE
#undef main

int yydebug, yy_flex_debug;
int yyparse(void) { return 0; }

int main(int argc, char **argv)
{
	FILE *f;
	int i;
	if (argc < 3) {
		fprintf(stderr, "usage: %s captured.symtypes symbol [symbol ...]\n", argv[0]);
		return 2;
	}
	f = fopen(argv[1], "r");
	if (!f) { perror(argv[1]); return 2; }
	read_reference(f);
	fclose(f);
	for (i = 0; i < HASH_BUCKETS; ++i) {
		struct symbol *s;
		for (s = symtab[i]; s; s = s->hash_next)
			s->is_declared = 1;
	}
	flag_warnings = 1;
	debugfile = stderr;
	if (getenv("GENKSYMS_REPLAY_DUMP"))
		flag_dump_defs = 1;
	for (i = 2; i < argc; ++i)
		export_symbol(argv[i]);
	return errors ? 1 : 0;
}
