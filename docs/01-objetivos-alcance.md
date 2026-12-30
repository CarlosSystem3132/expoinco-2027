# 01 · Objetivos y alcance

## Situación actual
Existen: la web en Astro (Hostinger) con plano de 52 stands de 9 m² por sectores y paquetes Oro, Platino y Diamante; la app `wa_replyflow` (Flutter + Kotlin, Android, ChatBot local sin IA ni internet); y los layouts de documentos EXPOINCO (WeasyPrint, Carta y A4). No hay gestión de cartera o ventas, panel ni backend.

Los procesos son manuales: cartera en Excel, documentos en Word/PDF, y respuestas de WhatsApp y correos uno por uno. Nada se sincroniza con la página.

## Objetivo
Automatizar la venta de stands con un inventario único, desde el primer contacto hasta el pago, dejando el cierre al ejecutivo.

## Objetivos específicos
1. Ningún stand se compromete dos veces.
2. El Admin centraliza las reglas de negocio desde un panel.
3. Cada ejecutivo opera su app personal, con su ChatBot, su agente de ventas, reglas y proveedores de IA. El Admin cuenta con un agente de supervisión comercial.
4. Documentos, correos y seguimiento quedan registrados.
5. Sin pago por IA ni por la API de WhatsApp.

## Incluye
API y base de datos · panel Admin · web conectada · app del ejecutivo en Flutter con SQLite: móvil Android y escritorio Windows, completa y con agente de IA · agente de supervisión en el panel Admin · plantillas y PDF · correo saliente · nutrición · reportes · auditoría.

## No incluye
API oficial de WhatsApp · pasarela de pago · facturación fiscal · firma electrónica · lectura o respuesta de correos entrantes · apps iOS y Mac (posibles posteriores) · publicación en Play Store · cuentas para empresas · otras ferias en el lanzamiento (el modelo sí guarda el evento).
