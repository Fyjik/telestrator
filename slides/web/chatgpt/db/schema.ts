import { integer, sqliteTable, text } from "drizzle-orm/sqlite-core";
export const boards = sqliteTable("boards", {
  owner: text("owner").primaryKey(),
  session: text("session").notNull(),
  rev: integer("rev").notNull(),
  data: text("data").notNull(),
});
