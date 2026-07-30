// SCM NestJS API의 HTTP·OpenAPI 진입점을 구성한다.
import "reflect-metadata";
import { ValidationPipe } from "@nestjs/common";
import { NestFactory } from "@nestjs/core";
import { DocumentBuilder, SwaggerModule } from "@nestjs/swagger";
import { AppModule } from "./app.module";

async function bootstrap(): Promise<void> {
  const app = await NestFactory.create(AppModule);
  app.setGlobalPrefix("api/v1");
  app.enableCors({ origin: process.env.SCM_WEB_ORIGIN ?? "http://localhost:3009" });
  app.useGlobalPipes(new ValidationPipe({ whitelist: true, forbidNonWhitelisted: true, transform: true }));

  const document = SwaggerModule.createDocument(
    app,
    new DocumentBuilder().setTitle("AX-SCM API").setVersion("v1").setDescription("SCM 운영 조회 API").build(),
  );
  SwaggerModule.setup("api/docs", app, document);

  await app.listen(Number(process.env.SCM_API_PORT ?? 4090));
}

void bootstrap();
