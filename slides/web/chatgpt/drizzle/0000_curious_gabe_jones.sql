CREATE TABLE `boards` (
	`owner` text PRIMARY KEY NOT NULL,
	`session` text NOT NULL,
	`rev` integer NOT NULL,
	`data` text NOT NULL
);
